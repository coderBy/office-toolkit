import csv
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
from datetime import datetime

import webview


INVALID_NAME_CHARS = r'[<>:"/\\|?*\x00-\x1f]'


class FileApi:
    def get_info(self):
        return "File Tool API is ready"

    def select_directory(self):
        """选择文件夹"""
        try:
            window = webview.windows[0]
            result = window.create_file_dialog(
                webview.FOLDER_DIALOG if not hasattr(webview, "FileDialog") else webview.FileDialog.FOLDER
            )
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f"Error selecting directory: {e}")
            return None

    def open_in_explorer(self, path):
        """在系统资源管理器中打开路径"""
        try:
            if not path:
                return {"success": False, "message": "路径不能为空"}
            normalized = os.path.normpath(path)
            if not os.path.exists(normalized):
                return {"success": False, "message": "目标路径不存在"}

            if sys.platform.startswith("win"):
                os.startfile(normalized)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", normalized])
            else:
                subprocess.Popen(["xdg-open", normalized])
            return {"success": True, "message": "已打开目标位置"}
        except Exception as e:
            print(f"Error opening path: {e}")
            return {"success": False, "message": f"打开失败: {e}"}

    def inspect_directory(self, directory, options=None):
        """扫描目录内容，用于前端预览"""
        options = options or {}
        try:
            if not directory or not os.path.isdir(directory):
                return {"success": False, "message": "目录不存在或不可访问"}

            recursive = bool(options.get("recursive", False))
            include_files = bool(options.get("include_files", True))
            include_dirs = bool(options.get("include_dirs", False))
            limit = max(int(options.get("limit", 500) or 500), 1)
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            name_keyword = str(options.get("name_keyword", "") or "").strip().lower()

            items = self._scan_entries(
                directory=directory,
                recursive=recursive,
                include_files=include_files,
                include_dirs=include_dirs,
                extension_filter=extension_filter,
                name_keyword=name_keyword
            )
            total_size = sum(item["size"] for item in items if item["type"] == "file")
            limited_items = items[:limit]

            return {
                "success": True,
                "message": f"扫描完成，共找到 {len(items)} 项",
                "directory": directory,
                "items": limited_items,
                "summary": {
                    "total_items": len(items),
                    "shown_items": len(limited_items),
                    "files": sum(1 for item in items if item["type"] == "file"),
                    "directories": sum(1 for item in items if item["type"] == "directory"),
                    "total_size": total_size,
                    "recursive": recursive
                }
            }
        except Exception as e:
            print(f"inspect_directory error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"扫描目录失败: {e}"}

    def create_folders(self, base_dir, options=None):
        """批量创建文件夹"""
        options = options or {}
        try:
            if not base_dir:
                return {"success": False, "message": "请选择目标目录"}
            os.makedirs(base_dir, exist_ok=True)

            mode = str(options.get("mode", "manual") or "manual")
            exist_strategy = str(options.get("exist_strategy", "rename") or "rename")
            if exist_strategy not in ["rename", "skip", "use_existing"]:
                return {"success": False, "message": f"不支持的同名目录策略: {exist_strategy}"}

            root_names = []
            if mode == "manual":
                root_names = self._split_lines(options.get("names_text", ""))
            elif mode == "sequence":
                count = max(int(options.get("count", 0) or 0), 0)
                start_index = int(options.get("start_index", 1) or 1)
                padding = max(int(options.get("padding", 2) or 2), 1)
                prefix = str(options.get("prefix", "folder_") or "")
                suffix = str(options.get("suffix", "") or "")
                if count < 1:
                    return {"success": False, "message": "顺序创建时，数量必须大于 0"}
                root_names = [
                    f"{prefix}{str(start_index + idx).zfill(padding)}{suffix}"
                    for idx in range(count)
                ]
            else:
                return {"success": False, "message": f"不支持的创建模式: {mode}"}

            child_names = self._split_lines(options.get("child_names_text", ""))
            created_folders = []
            skipped = []

            for raw_name in root_names:
                name = self._sanitize_name(raw_name)
                if not name:
                    continue

                folder_path, action = self._resolve_directory_target(
                    os.path.join(base_dir, name),
                    exist_strategy
                )
                if not folder_path:
                    skipped.append({"name": name, "reason": "目录已存在，已跳过"})
                    continue

                os.makedirs(folder_path, exist_ok=True)
                created_folders.append({"path": folder_path, "name": os.path.basename(folder_path), "action": action})

                for child_raw_name in child_names:
                    child_name = self._sanitize_name(child_raw_name)
                    if not child_name:
                        continue
                    child_path, child_action = self._resolve_directory_target(
                        os.path.join(folder_path, child_name),
                        exist_strategy
                    )
                    if not child_path:
                        skipped.append({"name": f"{os.path.basename(folder_path)}\\{child_name}", "reason": "子目录已存在，已跳过"})
                        continue
                    os.makedirs(child_path, exist_ok=True)
                    created_folders.append({"path": child_path, "name": child_name, "action": child_action})

            if not created_folders:
                return {"success": False, "message": "没有创建任何文件夹，请检查名称列表或同名策略"}

            return {
                "success": True,
                "message": f"创建完成，共创建 {len(created_folders)} 个文件夹",
                "base_dir": base_dir,
                "created_count": len(created_folders),
                "created_folders": created_folders,
                "skipped_count": len(skipped),
                "skipped": skipped
            }
        except Exception as e:
            print(f"create_folders error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"批量创建文件夹失败: {e}"}

    def rename_entries(self, directory, options=None):
        """批量重命名文件或文件夹"""
        options = options or {}
        try:
            if not directory or not os.path.isdir(directory):
                return {"success": False, "message": "源目录不存在"}

            recursive = bool(options.get("recursive", False))
            target_type = str(options.get("target_type", "files") or "files")
            rename_mode = str(options.get("rename_mode", "replace") or "replace")
            exist_strategy = str(options.get("exist_strategy", "rename") or "rename")
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            if exist_strategy not in ["rename", "skip"]:
                return {"success": False, "message": f"不支持的同名策略: {exist_strategy}"}

            include_files = target_type in ["files", "all"]
            include_dirs = target_type in ["folders", "all"]
            items = self._scan_entries(
                directory=directory,
                recursive=recursive,
                include_files=include_files,
                include_dirs=include_dirs,
                extension_filter=extension_filter if include_files else None,
                name_keyword=""
            )

            items.sort(key=lambda item: (item["depth"], item["path"]), reverse=True if include_dirs and recursive else False)

            renamed_items = []
            skipped = []
            sequence_index = int(options.get("start_index", 1) or 1)
            padding = max(int(options.get("padding", 3) or 3), 1)
            base_name = str(options.get("base_name", "item") or "item")

            for item in items:
                old_path = item["path"]
                old_name = item["name"]
                ext = item["extension"] if item["type"] == "file" else ""
                stem = item["stem"]

                if rename_mode == "replace":
                    find_text = str(options.get("find_text", "") or "")
                    replace_text = str(options.get("replace_text", "") or "")
                    case_sensitive = bool(options.get("case_sensitive", False))
                    if not find_text:
                        return {"success": False, "message": "查找文本不能为空"}
                    new_name = self._replace_name(old_name, find_text, replace_text, case_sensitive)
                elif rename_mode == "prefix_suffix":
                    prefix = str(options.get("prefix", "") or "")
                    suffix = str(options.get("suffix", "") or "")
                    if item["type"] == "file":
                        new_name = f"{prefix}{stem}{suffix}{ext}"
                    else:
                        new_name = f"{prefix}{old_name}{suffix}"
                elif rename_mode == "sequence":
                    index_text = str(sequence_index).zfill(padding)
                    if item["type"] == "file":
                        new_name = f"{base_name}_{index_text}{ext}"
                    else:
                        new_name = f"{base_name}_{index_text}"
                    sequence_index += 1
                else:
                    return {"success": False, "message": f"不支持的重命名模式: {rename_mode}"}

                new_name = self._sanitize_name(new_name, keep_extension=item["type"] == "file")
                if not new_name or new_name == old_name:
                    skipped.append({"path": old_path, "reason": "名称未变化或无效"})
                    continue

                new_path = os.path.join(os.path.dirname(old_path), new_name)
                new_path = self._resolve_file_or_dir_target(new_path, exist_strategy, is_dir=item["type"] == "directory")
                if not new_path:
                    skipped.append({"path": old_path, "reason": "目标名称已存在，已跳过"})
                    continue

                os.rename(old_path, new_path)
                renamed_items.append({
                    "old_path": old_path,
                    "new_path": new_path,
                    "old_name": old_name,
                    "new_name": os.path.basename(new_path),
                    "type": item["type"]
                })

            if not renamed_items:
                return {"success": False, "message": "没有重命名任何项目，请检查筛选条件或规则"}

            return {
                "success": True,
                "message": f"重命名完成，共处理 {len(renamed_items)} 项",
                "directory": directory,
                "renamed_count": len(renamed_items),
                "renamed_items": renamed_items,
                "skipped_count": len(skipped),
                "skipped": skipped
            }
        except Exception as e:
            print(f"rename_entries error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"批量重命名失败: {e}"}

    def create_files(self, base_dir, options=None):
        """批量创建文件"""
        options = options or {}
        try:
            if not base_dir:
                return {"success": False, "message": "请选择目标目录"}
            os.makedirs(base_dir, exist_ok=True)

            mode = str(options.get("mode", "manual") or "manual")
            extension = str(options.get("extension", ".txt") or ".txt").strip()
            if extension and not extension.startswith("."):
                extension = f".{extension}"
            exist_strategy = str(options.get("exist_strategy", "rename") or "rename")
            if exist_strategy not in ["rename", "skip", "overwrite"]:
                return {"success": False, "message": f"不支持的同名文件策略: {exist_strategy}"}

            names = []
            if mode == "manual":
                names = self._split_lines(options.get("names_text", ""))
            elif mode == "sequence":
                count = max(int(options.get("count", 0) or 0), 0)
                start_index = int(options.get("start_index", 1) or 1)
                padding = max(int(options.get("padding", 3) or 3), 1)
                prefix = str(options.get("prefix", "file_") or "")
                suffix = str(options.get("suffix", "") or "")
                if count < 1:
                    return {"success": False, "message": "顺序创建时，数量必须大于 0"}
                names = [
                    f"{prefix}{str(start_index + idx).zfill(padding)}{suffix}"
                    for idx in range(count)
                ]
            else:
                return {"success": False, "message": f"不支持的创建模式: {mode}"}

            content_template = str(options.get("content_template", "") or "")
            created_files = []
            skipped = []

            for index, raw_name in enumerate(names, start=1):
                name = self._sanitize_name(raw_name)
                if not name:
                    continue
                file_path = os.path.join(base_dir, f"{name}{extension}")
                file_path = self._resolve_file_or_dir_target(file_path, exist_strategy, is_dir=False)
                if not file_path:
                    skipped.append({"name": name, "reason": "文件已存在，已跳过"})
                    continue

                content = (
                    content_template
                    .replace("{name}", name)
                    .replace("{index}", str(index))
                    .replace("{date}", datetime.now().strftime("%Y-%m-%d"))
                )
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)

                created_files.append({
                    "name": os.path.basename(file_path),
                    "path": file_path,
                    "size": os.path.getsize(file_path)
                })

            if not created_files:
                return {"success": False, "message": "没有创建任何文件，请检查名称列表或同名策略"}

            return {
                "success": True,
                "message": f"创建完成，共创建 {len(created_files)} 个文件",
                "base_dir": base_dir,
                "created_count": len(created_files),
                "created_files": created_files,
                "skipped_count": len(skipped),
                "skipped": skipped
            }
        except Exception as e:
            print(f"create_files error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"批量创建文件失败: {e}"}

    def organize_files(self, source_dir, output_dir, options=None):
        """按规则整理文件，支持复制或移动"""
        options = options or {}
        try:
            if not source_dir or not os.path.isdir(source_dir):
                return {"success": False, "message": "源目录不存在"}
            if not output_dir:
                return {"success": False, "message": "请选择输出目录"}
            os.makedirs(output_dir, exist_ok=True)

            recursive = bool(options.get("recursive", True))
            action = str(options.get("action", "copy") or "copy")
            organize_by = str(options.get("organize_by", "extension") or "extension")
            exist_strategy = str(options.get("exist_strategy", "rename") or "rename")
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            if action not in ["copy", "move"]:
                return {"success": False, "message": f"不支持的整理方式: {action}"}
            if exist_strategy not in ["rename", "skip", "overwrite"]:
                return {"success": False, "message": f"不支持的同名策略: {exist_strategy}"}

            items = self._scan_entries(
                directory=source_dir,
                recursive=recursive,
                include_files=True,
                include_dirs=False,
                extension_filter=extension_filter,
                name_keyword=""
            )
            if not items:
                return {"success": False, "message": "未找到符合条件的文件"}

            created_items = []
            skipped = []
            category_stats = {}

            for item in items:
                category = self._build_organize_category(item, organize_by)
                target_dir = os.path.join(output_dir, category)
                os.makedirs(target_dir, exist_ok=True)

                target_path = os.path.join(target_dir, item["name"])
                target_path = self._resolve_file_or_dir_target(target_path, exist_strategy, is_dir=False)
                if not target_path:
                    skipped.append({"path": item["path"], "reason": "目标文件已存在，已跳过"})
                    continue

                if action == "copy":
                    shutil.copy2(item["path"], target_path)
                else:
                    if os.path.abspath(item["path"]) == os.path.abspath(target_path):
                        skipped.append({"path": item["path"], "reason": "源文件与目标文件相同，已跳过"})
                        continue
                    shutil.move(item["path"], target_path)

                created_items.append({
                    "source_path": item["path"],
                    "target_path": target_path,
                    "category": category,
                    "size": item["size"]
                })
                category_stats[category] = category_stats.get(category, 0) + 1

            if not created_items:
                return {"success": False, "message": "没有整理任何文件，请检查规则或冲突策略"}

            return {
                "success": True,
                "message": f"整理完成，共处理 {len(created_items)} 个文件",
                "source_dir": source_dir,
                "output_dir": output_dir,
                "processed_count": len(created_items),
                "processed_items": created_items,
                "category_stats": category_stats,
                "skipped_count": len(skipped),
                "skipped": skipped
            }
        except Exception as e:
            print(f"organize_files error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"文件整理失败: {e}"}

    def export_manifest(self, directory, output_dir, options=None):
        """导出文件清单"""
        options = options or {}
        try:
            if not directory or not os.path.isdir(directory):
                return {"success": False, "message": "源目录不存在"}
            if not output_dir:
                return {"success": False, "message": "请选择输出目录"}
            os.makedirs(output_dir, exist_ok=True)

            recursive = bool(options.get("recursive", True))
            include_files = bool(options.get("include_files", True))
            include_dirs = bool(options.get("include_dirs", True))
            output_format = str(options.get("output_format", "csv") or "csv").lower()
            output_name = self._sanitize_name(str(options.get("output_name", "file_manifest") or "file_manifest"))
            if output_format not in ["csv", "json"]:
                return {"success": False, "message": f"不支持的导出格式: {output_format}"}

            items = self._scan_entries(
                directory=directory,
                recursive=recursive,
                include_files=include_files,
                include_dirs=include_dirs,
                extension_filter=None,
                name_keyword=""
            )
            if not items:
                return {"success": False, "message": "没有可导出的目录内容"}

            output_path = self._resolve_file_or_dir_target(
                os.path.join(output_dir, f"{output_name}.{output_format}"),
                "rename",
                is_dir=False
            )

            if output_format == "csv":
                fieldnames = ["name", "type", "extension", "size", "relative_path", "modified_time", "parent_dir"]
                with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    for item in items:
                        writer.writerow({
                            "name": item["name"],
                            "type": item["type"],
                            "extension": item["extension"],
                            "size": item["size"],
                            "relative_path": item["relative_path"],
                            "modified_time": item["modified_time"],
                            "parent_dir": item["parent_dir"]
                        })
            else:
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(items, f, ensure_ascii=False, indent=2)

            return {
                "success": True,
                "message": f"清单导出完成，共导出 {len(items)} 条记录",
                "directory": directory,
                "output_dir": output_dir,
                "output_path": output_path,
                "record_count": len(items)
            }
        except Exception as e:
            print(f"export_manifest error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"导出文件清单失败: {e}"}

    def preview_collect_files(self, source_dirs, options=None):
        """预览按文件名匹配到的文件"""
        options = options or {}
        try:
            normalized_dirs = self._normalize_source_dirs(source_dirs)
            if not normalized_dirs:
                return {"success": False, "message": "请至少提供一个源目录"}

            queries = self._split_name_queries(options.get("names_text", ""))
            if not queries:
                return {"success": False, "message": "请至少填写一个文件名称"}

            recursive = bool(options.get("recursive", True))
            match_mode = str(options.get("match_mode", "exact") or "exact").lower()
            case_sensitive = bool(options.get("case_sensitive", False))
            preserve_structure = bool(options.get("preserve_structure", False))
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            limit = max(int(options.get("limit", 300) or 300), 1)
            if match_mode not in ["exact", "contains"]:
                return {"success": False, "message": f"不支持的匹配方式: {match_mode}"}

            matched_items, matched_queries, unmatched_queries = self._find_entries_by_names(
                source_dirs=normalized_dirs,
                queries=queries,
                recursive=recursive,
                match_mode=match_mode,
                case_sensitive=case_sensitive,
                extension_filter=extension_filter
            )
            limited_items = matched_items[:limit]
            total_size = sum(item["size"] for item in matched_items)

            return {
                "success": True,
                "message": f"预览完成，共匹配到 {len(matched_items)} 个文件",
                "source_dirs": normalized_dirs,
                "items": limited_items,
                "summary": {
                    "source_dir_count": len(normalized_dirs),
                    "requested_count": len(queries),
                    "matched_keyword_count": len(matched_queries),
                    "unmatched_keyword_count": len(unmatched_queries),
                    "matched_file_count": len(matched_items),
                    "shown_items": len(limited_items),
                    "total_size": total_size,
                    "recursive": recursive,
                    "preserve_structure": preserve_structure,
                    "extension_filter_count": len(extension_filter or [])
                },
                "matched_keywords": matched_queries,
                "unmatched_keywords": unmatched_queries
            }
        except Exception as e:
            print(f"preview_collect_files error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"预览提取文件失败: {e}"}

    def collect_files_by_names(self, source_dirs, output_dir, options=None):
        """按文件名从多个目录中提取文件到单一目录"""
        options = options or {}
        try:
            normalized_dirs = self._normalize_source_dirs(source_dirs)
            if not normalized_dirs:
                return {"success": False, "message": "请至少提供一个源目录"}
            if not output_dir:
                return {"success": False, "message": "请选择输出位置"}
            os.makedirs(output_dir, exist_ok=True)

            queries = self._split_name_queries(options.get("names_text", ""))
            if not queries:
                return {"success": False, "message": "请至少填写一个文件名称"}

            recursive = bool(options.get("recursive", True))
            match_mode = str(options.get("match_mode", "exact") or "exact").lower()
            case_sensitive = bool(options.get("case_sensitive", False))
            action = str(options.get("action", "copy") or "copy").lower()
            exist_strategy = str(options.get("exist_strategy", "rename") or "rename").lower()
            preserve_structure = bool(options.get("preserve_structure", False))
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            result_folder_name = self._sanitize_name(
                str(options.get("result_folder_name", "提取结果") or "提取结果")
            ) or "提取结果"

            if match_mode not in ["exact", "contains"]:
                return {"success": False, "message": f"不支持的匹配方式: {match_mode}"}
            if action not in ["copy", "move"]:
                return {"success": False, "message": f"不支持的提取方式: {action}"}
            if exist_strategy not in ["rename", "skip", "overwrite"]:
                return {"success": False, "message": f"不支持的同名策略: {exist_strategy}"}

            matched_items, matched_queries, unmatched_queries = self._find_entries_by_names(
                source_dirs=normalized_dirs,
                queries=queries,
                recursive=recursive,
                match_mode=match_mode,
                case_sensitive=case_sensitive,
                extension_filter=extension_filter
            )
            if not matched_items:
                return {"success": False, "message": "未找到符合条件的文件，请检查文件名称或匹配方式"}

            target_dir, _ = self._resolve_directory_target(
                os.path.join(output_dir, result_folder_name),
                "rename"
            )
            os.makedirs(target_dir, exist_ok=True)

            processed_items = []
            skipped = []

            for item in matched_items:
                target_path = self._build_collect_target_path(target_dir, item, preserve_structure)
                target_parent = os.path.dirname(target_path)
                if target_parent:
                    os.makedirs(target_parent, exist_ok=True)
                target_path = self._resolve_file_or_dir_target(target_path, exist_strategy, is_dir=False)
                if not target_path:
                    skipped.append({"path": item["path"], "reason": "目标文件已存在，已跳过"})
                    continue

                if action == "copy":
                    shutil.copy2(item["path"], target_path)
                else:
                    if os.path.abspath(item["path"]) == os.path.abspath(target_path):
                        skipped.append({"path": item["path"], "reason": "源文件与目标文件相同，已跳过"})
                        continue
                    shutil.move(item["path"], target_path)

                processed_items.append({
                    "source_path": item["path"],
                    "target_path": target_path,
                    "name": os.path.basename(target_path),
                    "source_dir": item["source_dir"],
                    "source_dir_label": item["source_dir_label"],
                    "relative_path": item["relative_path"],
                    "matched_keyword": item["matched_keyword"],
                    "size": item["size"]
                })

            if not processed_items:
                return {"success": False, "message": "没有提取任何文件，请检查冲突策略"}

            return {
                "success": True,
                "message": f"提取完成，共处理 {len(processed_items)} 个文件",
                "source_dirs": normalized_dirs,
                "output_dir": output_dir,
                "target_dir": target_dir,
                "processed_count": len(processed_items),
                "processed_items": processed_items,
                "skipped_count": len(skipped),
                "skipped": skipped,
                "matched_keyword_count": len(matched_queries),
                "unmatched_keywords": unmatched_queries,
                "preserve_structure": preserve_structure,
                "extension_filter_count": len(extension_filter or [])
            }
        except Exception as e:
            print(f"collect_files_by_names error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"按文件名提取文件失败: {e}"}

    def export_collect_report(self, source_dirs, output_dir, options=None):
        """导出匹配结果清单或未命中名称清单"""
        options = options or {}
        try:
            normalized_dirs = self._normalize_source_dirs(source_dirs)
            if not normalized_dirs:
                return {"success": False, "message": "请至少提供一个源目录"}
            if not output_dir:
                return {"success": False, "message": "请选择输出位置"}
            os.makedirs(output_dir, exist_ok=True)

            queries = self._split_name_queries(options.get("names_text", ""))
            if not queries:
                return {"success": False, "message": "请至少填写一个文件名称"}

            recursive = bool(options.get("recursive", True))
            match_mode = str(options.get("match_mode", "exact") or "exact").lower()
            case_sensitive = bool(options.get("case_sensitive", False))
            extension_filter = self._parse_extensions(options.get("extensions_text", ""))
            report_type = str(options.get("report_type", "matched") or "matched").lower()
            output_format = str(options.get("output_format", "csv") or "csv").lower()
            report_name = self._sanitize_name(
                str(options.get("report_name", "按文件名提取清单") or "按文件名提取清单")
            ) or "按文件名提取清单"

            if match_mode not in ["exact", "contains"]:
                return {"success": False, "message": f"不支持的匹配方式: {match_mode}"}
            if report_type not in ["matched", "unmatched"]:
                return {"success": False, "message": f"不支持的清单类型: {report_type}"}
            if output_format not in ["csv", "json"]:
                return {"success": False, "message": f"不支持的导出格式: {output_format}"}

            matched_items, _, unmatched_queries = self._find_entries_by_names(
                source_dirs=normalized_dirs,
                queries=queries,
                recursive=recursive,
                match_mode=match_mode,
                case_sensitive=case_sensitive,
                extension_filter=extension_filter
            )
            suffix_name = "匹配结果清单" if report_type == "matched" else "未命中名称清单"
            output_path = self._resolve_file_or_dir_target(
                os.path.join(output_dir, f"{report_name}_{suffix_name}.{output_format}"),
                "rename",
                is_dir=False
            )

            if report_type == "matched":
                records = [
                    {
                        "name": item["name"],
                        "matched_keyword": item["matched_keyword"],
                        "source_dir_label": item["source_dir_label"],
                        "source_dir": item["source_dir"],
                        "relative_path": item["relative_path"],
                        "size": item["size"],
                        "modified_time": item["modified_time"]
                    }
                    for item in matched_items
                ]
                if output_format == "csv":
                    fieldnames = [
                        "name",
                        "matched_keyword",
                        "source_dir_label",
                        "source_dir",
                        "relative_path",
                        "size",
                        "modified_time"
                    ]
                    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
                        writer = csv.DictWriter(f, fieldnames=fieldnames)
                        writer.writeheader()
                        for record in records:
                            writer.writerow(record)
                else:
                    with open(output_path, "w", encoding="utf-8") as f:
                        json.dump(records, f, ensure_ascii=False, indent=2)
                message = f"匹配结果清单已导出，共 {len(records)} 条记录"
                record_count = len(records)
            else:
                records = [{"query": query} for query in unmatched_queries]
                if output_format == "csv":
                    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
                        writer = csv.DictWriter(f, fieldnames=["query"])
                        writer.writeheader()
                        for record in records:
                            writer.writerow(record)
                else:
                    with open(output_path, "w", encoding="utf-8") as f:
                        json.dump(records, f, ensure_ascii=False, indent=2)
                message = f"未命中名称清单已导出，共 {len(records)} 条记录"
                record_count = len(records)

            return {
                "success": True,
                "message": message,
                "report_type": report_type,
                "output_dir": output_dir,
                "output_path": output_path,
                "record_count": record_count
            }
        except Exception as e:
            print(f"export_collect_report error: {e}")
            traceback.print_exc()
            return {"success": False, "message": f"导出提取清单失败: {e}"}

    def _scan_entries(self, directory, recursive=False, include_files=True, include_dirs=False, extension_filter=None, name_keyword=""):
        items = []
        base_dir = os.path.abspath(directory)

        if recursive:
            walker = os.walk(base_dir)
            for root, dirnames, filenames in walker:
                if include_dirs:
                    for dirname in dirnames:
                        full_path = os.path.join(root, dirname)
                        item = self._build_entry(full_path, base_dir, "directory")
                        if self._match_entry(item, extension_filter, name_keyword):
                            items.append(item)
                if include_files:
                    for filename in filenames:
                        full_path = os.path.join(root, filename)
                        item = self._build_entry(full_path, base_dir, "file")
                        if self._match_entry(item, extension_filter, name_keyword):
                            items.append(item)
        else:
            for entry in os.scandir(base_dir):
                if entry.is_dir() and include_dirs:
                    item = self._build_entry(entry.path, base_dir, "directory")
                    if self._match_entry(item, extension_filter, name_keyword):
                        items.append(item)
                elif entry.is_file() and include_files:
                    item = self._build_entry(entry.path, base_dir, "file")
                    if self._match_entry(item, extension_filter, name_keyword):
                        items.append(item)

        items.sort(key=lambda item: item["relative_path"].lower())
        return items

    def _build_entry(self, full_path, base_dir, entry_type):
        stat_result = os.stat(full_path)
        name = os.path.basename(full_path)
        stem, ext = os.path.splitext(name)
        relative_path = os.path.relpath(full_path, base_dir)
        parent_dir = os.path.dirname(relative_path)
        return {
            "name": name,
            "stem": stem,
            "extension": ext.lower() if entry_type == "file" else "",
            "type": entry_type,
            "size": stat_result.st_size if entry_type == "file" else 0,
            "path": full_path,
            "relative_path": relative_path,
            "parent_dir": "" if parent_dir == "." else parent_dir,
            "modified_time": datetime.fromtimestamp(stat_result.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "depth": relative_path.count(os.sep)
        }

    def _match_entry(self, item, extension_filter, name_keyword):
        if name_keyword and name_keyword not in item["name"].lower():
            return False
        if extension_filter and item["type"] == "file":
            if item["extension"].lower() not in extension_filter:
                return False
        return True

    def _normalize_source_dirs(self, source_dirs):
        normalized_dirs = []
        seen = set()
        for raw_dir in source_dirs or []:
            if not raw_dir:
                continue
            normalized = os.path.normpath(str(raw_dir).strip())
            lowered = normalized.lower()
            if not normalized or lowered in seen:
                continue
            if not os.path.isdir(normalized):
                continue
            normalized_dirs.append(normalized)
            seen.add(lowered)
        return normalized_dirs

    def _split_name_queries(self, text):
        replaced = str(text or "").replace("\r", "\n").replace(";", "\n").replace(",", "\n")
        return [line.strip() for line in replaced.split("\n") if line.strip()]

    def _find_entries_by_names(self, source_dirs, queries, recursive, match_mode, case_sensitive, extension_filter=None):
        matched_items = []
        matched_paths = set()
        matched_query_keys = set()
        source_dir_labels = self._build_source_dir_labels(source_dirs)

        for source_dir in source_dirs:
            items = self._scan_entries(
                directory=source_dir,
                recursive=recursive,
                include_files=True,
                include_dirs=False,
                extension_filter=extension_filter,
                name_keyword=""
            )
            for item in items:
                matched_query = self._match_query_against_item(item, queries, match_mode, case_sensitive)
                if not matched_query:
                    continue
                normalized_path = os.path.normcase(os.path.abspath(item["path"]))
                if normalized_path in matched_paths:
                    continue
                matched_paths.add(normalized_path)
                query_key = matched_query if case_sensitive else matched_query.lower()
                matched_query_keys.add(query_key)
                enriched_item = dict(item)
                enriched_item["source_dir"] = source_dir
                enriched_item["source_dir_label"] = source_dir_labels.get(source_dir, "source")
                enriched_item["matched_keyword"] = matched_query
                matched_items.append(enriched_item)

        query_lookup = {
            (query if case_sensitive else query.lower()): query
            for query in queries
        }
        unmatched_queries = [
            original_query
            for query_key, original_query in query_lookup.items()
            if query_key not in matched_query_keys
        ]

        matched_items.sort(key=lambda item: (item["name"].lower(), item["source_dir"].lower(), item["relative_path"].lower()))
        matched_queries = [
            original_query
            for query_key, original_query in query_lookup.items()
            if query_key in matched_query_keys
        ]
        return matched_items, matched_queries, unmatched_queries

    def _build_source_dir_labels(self, source_dirs):
        labels = {}
        label_counts = {}

        for index, source_dir in enumerate(source_dirs, start=1):
            base_name = os.path.basename(os.path.normpath(source_dir))
            safe_base = self._sanitize_name(base_name) or f"source_{index}"
            safe_key = safe_base.lower()
            next_count = label_counts.get(safe_key, 0) + 1
            label_counts[safe_key] = next_count
            label = safe_base if next_count == 1 else f"{safe_base}_{next_count}"
            labels[source_dir] = label
        return labels

    def _build_collect_target_path(self, target_dir, item, preserve_structure):
        if preserve_structure:
            return os.path.join(target_dir, item["source_dir_label"], item["relative_path"])
        return os.path.join(target_dir, item["name"])

    def _match_query_against_item(self, item, queries, match_mode, case_sensitive):
        name_value = item["name"] if case_sensitive else item["name"].lower()
        stem_value = item["stem"] if case_sensitive else item["stem"].lower()

        for query in queries:
            compare_value = query if case_sensitive else query.lower()
            compare_target = name_value if os.path.splitext(query)[1] else stem_value
            if match_mode == "exact" and compare_target == compare_value:
                return query
            if match_mode == "contains" and compare_value in compare_target:
                return query
        return None

    def _split_lines(self, text):
        return [line.strip() for line in str(text or "").replace("\r", "\n").split("\n") if line.strip()]

    def _parse_extensions(self, text):
        values = self._split_lines(str(text or "").replace(",", "\n").replace(";", "\n"))
        if not values:
            return None
        result = set()
        for value in values:
            ext = value.strip().lower()
            if not ext:
                continue
            if not ext.startswith("."):
                ext = f".{ext}"
            result.add(ext)
        return result or None

    def _sanitize_name(self, name, keep_extension=False):
        raw_name = str(name or "").strip()
        if not raw_name:
            return ""
        if keep_extension and "." in raw_name and not raw_name.startswith("."):
            stem, ext = os.path.splitext(raw_name)
            safe_stem = re.sub(INVALID_NAME_CHARS, "_", stem).strip(" .")
            safe_ext = re.sub(INVALID_NAME_CHARS, "_", ext)
            return f"{safe_stem}{safe_ext}" if safe_stem else ""
        sanitized = re.sub(INVALID_NAME_CHARS, "_", raw_name).strip(" .")
        return sanitized

    def _resolve_directory_target(self, path, exist_strategy):
        normalized = os.path.normpath(path)
        if not os.path.exists(normalized):
            return normalized, "created"
        if exist_strategy == "use_existing":
            return normalized, "use_existing"
        if exist_strategy == "skip":
            return None, "skipped"
        if exist_strategy == "rename":
            return self._append_counter(normalized, is_dir=True), "renamed"
        return None, "skipped"

    def _resolve_file_or_dir_target(self, path, exist_strategy, is_dir=False):
        normalized = os.path.normpath(path)
        if not os.path.exists(normalized):
            return normalized
        if exist_strategy == "overwrite" and not is_dir:
            return normalized
        if exist_strategy == "skip":
            return None
        if exist_strategy == "rename":
            return self._append_counter(normalized, is_dir=is_dir)
        return None

    def _append_counter(self, path, is_dir=False):
        directory = os.path.dirname(path)
        basename = os.path.basename(path)
        if is_dir:
            stem = basename
            ext = ""
        else:
            stem, ext = os.path.splitext(basename)
        counter = 1
        while True:
            new_name = f"{stem}_{counter}{ext}"
            new_path = os.path.join(directory, new_name)
            if not os.path.exists(new_path):
                return new_path
            counter += 1

    def _replace_name(self, original_name, find_text, replace_text, case_sensitive):
        if case_sensitive:
            return original_name.replace(find_text, replace_text)
        pattern = re.compile(re.escape(find_text), re.IGNORECASE)
        return pattern.sub(replace_text, original_name)

    def _build_organize_category(self, item, organize_by):
        if organize_by == "extension":
            return item["extension"][1:].upper() if item["extension"] else "NO_EXTENSION"
        if organize_by == "modified_date":
            return item["modified_time"][:7]
        if organize_by == "first_letter":
            first_char = item["stem"][:1].upper()
            if first_char and first_char.isalpha():
                return first_char
            return "OTHER"
        if organize_by == "size_range":
            size = item["size"]
            if size < 1024 * 1024:
                return "LT_1MB"
            if size < 10 * 1024 * 1024:
                return "1MB_TO_10MB"
            if size < 100 * 1024 * 1024:
                return "10MB_TO_100MB"
            return "GE_100MB"
        return "OTHERS"
