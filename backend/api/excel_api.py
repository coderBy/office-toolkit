import webview
import pandas as pd
import os
import traceback
import openpyxl
import shutil
import csv

class ExcelApi:
    def get_info(self):
        return "Excel Tool API is ready"

    def select_file(self):
        """选择单个文件"""
        try:
            window = webview.windows[0]
            file_types = ('Excel Files (*.xlsx;*.xls)', 'CSV Files (*.csv)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN, 
                allow_multiple=False, 
                file_types=file_types
            )
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f"Error selecting file: {e}")
            return None

    def select_directory(self):
        """选择保存文件夹"""
        try:
            window = webview.windows[0]
            result = window.create_file_dialog(webview.FOLDER_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.FOLDER)
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f"Error selecting directory: {e}")
            return None

    def split_file(self, file_path, sheet_name, split_mode, split_params, output_dir, options=None):
        """拆分文件并保留格式"""
        options = options or {}

        try:
            if not file_path or not os.path.exists(file_path):
                return {"success": False, "message": "源文件不存在"}
            if not output_dir:
                return {"success": False, "message": "请选择保存目录"}

            try:
                header_rows = max(int(options.get('header_rows', 1) or 1), 1)
            except (TypeError, ValueError):
                return {"success": False, "message": "表头行数必须为大于等于 1 的整数"}

            naming_template = str(options.get('naming_template', '{base_name}_{suffix}') or '').strip() or '{base_name}_{suffix}'
            if '{suffix}' not in naming_template:
                return {"success": False, "message": "命名规则中必须包含 {suffix}"}

            create_subfolder = bool(options.get('create_subfolder', False))
            exist_strategy = options.get('exist_strategy', 'overwrite')
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {"success": False, "message": f"不支持的同名文件策略: {exist_strategy}"}

            from datetime import datetime
            date_str = datetime.now().strftime("%Y%m%d")
            
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            ext = os.path.splitext(file_path)[1].lower()
            base_name = os.path.splitext(os.path.basename(file_path))[0]

            if ext not in ['.xls', '.xlsx', '.csv']:
                return {"success": False, "message": f"不支持的文件格式: {ext}"}

            if ext == '.csv':
                csv_config = self._detect_csv_config(file_path)
                df = pd.read_csv(
                    file_path,
                    encoding=csv_config["encoding"] or 'utf-8-sig',
                    sep=csv_config["delimiter"],
                    header=header_rows - 1
                )
                result = self._split_dataframe_to_files(
                    df=df,
                    base_name=base_name,
                    output_dir=output_dir,
                    split_mode=split_mode,
                    split_params=split_params,
                    naming_template=naming_template,
                    create_subfolder=create_subfolder,
                    exist_strategy=exist_strategy,
                    output_ext='.csv',
                    date_str=date_str,
                    sheet_name='CSV 数据'
                )
                if not result["success"]:
                    return result
                return {"success": True, "message": f"CSV拆分成功，共生成 {result['created_count']} 个文件！"}

            if ext == '.xls':
                excel_file = pd.ExcelFile(file_path)
                actual_sheet_name = sheet_name if sheet_name in excel_file.sheet_names else excel_file.sheet_names[0]
                df = excel_file.parse(actual_sheet_name, header=header_rows - 1)
                result = self._split_dataframe_to_files(
                    df=df,
                    base_name=base_name,
                    output_dir=output_dir,
                    split_mode=split_mode,
                    split_params=split_params,
                    naming_template=naming_template,
                    create_subfolder=create_subfolder,
                    exist_strategy=exist_strategy,
                    output_ext='.xlsx',
                    date_str=date_str,
                    sheet_name=actual_sheet_name
                )
                if not result["success"]:
                    return result
                return {
                    "success": True,
                    "message": f"拆分成功，共生成 {result['created_count']} 个文件！源文件为 .xls，结果已导出为 .xlsx 以确保兼容性。"
                }

            # 对于 Excel 文件，使用 openpyxl 复制并删除行以保留格式
            wb = openpyxl.load_workbook(file_path, data_only=True)
            if sheet_name not in wb.sheetnames:
                wb.close()
                return {"success": False, "message": f"找不到工作表: {sheet_name}"}
            ws = wb[sheet_name]
            
            splits = {}  # 键为文件名后缀，值为要保留的行号列表（从 header_rows + 1 开始）
            
            if split_mode == 'rows':
                try:
                    chunk_size = int(split_params)
                except (TypeError, ValueError):
                    wb.close()
                    return {"success": False, "message": "每份行数必须为大于等于 1 的整数"}
                if chunk_size < 1:
                    wb.close()
                    return {"success": False, "message": "每份行数必须大于等于 1"}
                current_chunk = 1
                current_count = 0
                for r in range(header_rows + 1, ws.max_row + 1):
                    # 检查是否为空行
                    if all(ws.cell(row=r, column=c).value is None for c in range(1, ws.max_column + 1)):
                        continue
                    suffix = f"part_{current_chunk}"
                    if suffix not in splits:
                        splits[suffix] = []
                    splits[suffix].append(r)
                    current_count += 1
                    if current_count >= chunk_size:
                        current_chunk += 1
                        current_count = 0
            
            elif split_mode == 'columns':
                if not split_params:
                    wb.close()
                    return {"success": False, "message": "请至少选择一列作为拆分依据"}
                col_indices = []
                for name in split_params:
                    found = False
                    for r_idx in range(1, header_rows + 1):
                        row_vals = [cell.value for cell in ws[r_idx]]
                        if name in row_vals:
                            col_indices.append(row_vals.index(name) + 1)
                            found = True
                            break
                    if not found:
                        wb.close()
                        return {"success": False, "message": f"列名 '{name}' 未在表头前 {header_rows} 行中找到"}
                
                for r in range(header_rows + 1, ws.max_row + 1):
                    if all(ws.cell(row=r, column=c).value is None for c in range(1, ws.max_column + 1)):
                        continue
                    vals = []
                    for c_idx in col_indices:
                        v = ws.cell(row=r, column=c_idx).value
                        vals.append(str(v) if v is not None else "空")
                    
                    suffix = "_".join(vals)
                    for char in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
                        suffix = suffix.replace(char, '_')
                    
                    if suffix not in splits:
                        splits[suffix] = []
                    splits[suffix].append(r)
            else:
                wb.close()
                return {"success": False, "message": f"不支持的拆分方式: {split_mode}"}
            
            wb.close()
            
            if not splits:
                return {"success": False, "message": "没有找到可拆分的数据。"}

            # 开始生成文件
            created_count = 0
            for suffix, keep_rows in splits.items():
                out_path = self._build_split_output_path(
                    output_dir=output_dir,
                    suffix=suffix,
                    create_subfolder=create_subfolder,
                    base_name=base_name,
                    naming_template=naming_template,
                    date_str=date_str,
                    output_ext=ext,
                    exist_strategy=exist_strategy
                )
                if not out_path:
                    continue
                
                # 复制原文件
                shutil.copy(file_path, out_path)
                
                # 打开新文件并清理
                out_wb = openpyxl.load_workbook(out_path)
                
                # 删除其他工作表（可选，这里我们删除以保证每个文件只包含需要的数据）
                for name in out_wb.sheetnames:
                    if name != sheet_name:
                        del out_wb[name]
                        
                out_ws = out_wb[sheet_name]
                keep_set = set(keep_rows)
                for r in range(1, header_rows + 1):
                    keep_set.add(r)  # 保留表头
                
                # 找出需要删除的行范围（从后往前删）
                delete_ranges = []
                current_start = None
                current_end = None
                
                for r in range(out_ws.max_row, 0, -1):
                    if r not in keep_set:
                        if current_end is None:
                            current_end = r
                            current_start = r
                        else:
                            current_start = r
                    else:
                        if current_end is not None:
                            delete_ranges.append((current_start, current_end))
                            current_end = None
                            current_start = None
                if current_end is not None:
                    delete_ranges.append((current_start, current_end))
                    
                for start, end in delete_ranges:
                    out_ws.delete_rows(start, end - start + 1)
                    
                out_wb.save(out_path)
                out_wb.close()
                created_count += 1
                
            return {"success": True, "message": f"拆分成功，共生成 {created_count} 个文件！"}
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Split file error:\n{error_msg}")
            return {"success": False, "message": f"拆分失败: {str(e)}"}

    def select_files(self):
        """选择需要合并的 Excel 或 CSV 文件"""
        try:
            window = webview.windows[0]
            # pywebview 要求文件类型的格式为 "描述 (*.ext1;*.ext2...)" 
            # 实际上有些平台实现需要分号分隔，正确的写法应该是 "Excel/CSV Files (*.xlsx;*.xls;*.csv)"
            # 但为了更好的兼容性，有时候使用 "Excel Files (*.xlsx;*.xls)" 和 "CSV Files (*.csv)" 会更好。
            file_types = ('Excel Files (*.xlsx;*.xls)', 'CSV Files (*.csv)', 'All files (*.*)')
            # 打开多选文件对话框
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN, 
                allow_multiple=True, 
                file_types=file_types
            )
            # result 可能是 tuple (macOS/Linux) 或 list (Windows)，统一转换为 list
            if result:
                return list(result)
            return []
        except Exception as e:
            print(f"Error selecting files: {e}")
            return []

    def select_save_path(self, default_name='合并结果.xlsx'):
        """选择保存合并后文件的路径"""
        try:
            window = webview.windows[0]
            save_filename = default_name
            file_types = ('Excel Files (*.xlsx)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.SAVE_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.SAVE, 
                save_filename=save_filename, 
                file_types=file_types
            )
            if result:
                # result 通常是字符串或单个元素的元组
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f"Error selecting save path: {e}")
            return None

    def inspect_merge_files(self, file_paths, options=None):
        """检查待合并文件的结构、Sheet 和列信息，用于合并前预检"""
        if not file_paths:
            return {"success": False, "message": "没有选择任何文件"}

        options = self._normalize_merge_options(options)
        files = []
        readable_files = []

        try:
            for file_path in file_paths:
                meta = self._read_file_with_meta(
                    file_path,
                    sheet_mode=options['sheet_mode'],
                    target_sheet_name=options['target_sheet_name'],
                    text_format_mode=options['text_format_mode'],
                    text_columns=options['text_columns'],
                    load_data=True
                )

                file_item = {
                    "path": file_path,
                    "name": os.path.basename(file_path),
                    "file_type": meta.get("file_type"),
                    "sheet_names": meta.get("sheet_names", []),
                    "selected_sheet": meta.get("selected_sheet"),
                    "row_count": meta.get("row_count", 0),
                    "column_count": meta.get("column_count", 0),
                    "columns": meta.get("columns", []),
                    "encoding": meta.get("encoding"),
                    "delimiter": meta.get("delimiter"),
                    "readable": meta.get("success", False),
                    "warnings": meta.get("warnings", []),
                    "errors": meta.get("errors", [])
                }
                files.append(file_item)

                if meta.get("success"):
                    readable_files.append(file_item)

            union_columns = []
            common_columns = []
            header_mismatch_files = []
            missing_sheet_files = []
            empty_files = []

            if readable_files:
                base_columns = readable_files[0]["columns"]
                union_columns = list(base_columns)
                common_columns = list(base_columns)

                for item in readable_files[1:]:
                    for col in item["columns"]:
                        if col not in union_columns:
                            union_columns.append(col)
                    common_columns = [col for col in common_columns if col in item["columns"]]
                    if item["columns"] != base_columns:
                        header_mismatch_files.append(item["name"])

                if readable_files[0]["row_count"] == 0:
                    empty_files.append(readable_files[0]["name"])

                for item in readable_files[1:]:
                    if item["row_count"] == 0:
                        empty_files.append(item["name"])

            for item in files:
                if options['sheet_mode'] == 'by_name' and not item["selected_sheet"]:
                    missing_sheet_files.append(item["name"])

            can_merge_strictly = len(readable_files) == len(files) and not header_mismatch_files and not missing_sheet_files
            estimated_total_rows = sum(item["row_count"] for item in readable_files)

            summary = {
                "total_files": len(files),
                "readable_files": len(readable_files),
                "unreadable_files": len(files) - len(readable_files),
                "estimated_total_rows": estimated_total_rows
            }

            global_analysis = {
                "common_columns": common_columns,
                "union_columns": union_columns,
                "missing_sheet_files": missing_sheet_files,
                "header_mismatch_files": header_mismatch_files,
                "empty_files": empty_files,
                "estimated_total_rows": estimated_total_rows,
                "can_merge_strictly": can_merge_strictly
            }

            return {
                "success": True,
                "message": "检查完成",
                "summary": summary,
                "files": files,
                "global_analysis": global_analysis
            }

        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Inspect merge files error:\n{error_msg}")
            return {"success": False, "message": f"检查失败: {str(e)}"}

    def merge_files(self, file_paths, merge_mode=None, add_source_column=False, save_path=None, text_format_mode='none', text_columns=None):
        """合并文件，兼容旧版参数和新版 options 配置"""
        if not file_paths:
            return {"success": False, "message": "没有选择任何文件"}

        if isinstance(merge_mode, dict):
            options = self._normalize_merge_options(merge_mode)
            save_path = options.get('save_path')
        else:
            options = self._normalize_merge_options({
                "merge_mode": merge_mode,
                "add_source_column": add_source_column,
                "save_path": save_path,
                "text_format_mode": text_format_mode,
                "text_columns": text_columns or []
            })

        if not save_path:
            return {"success": False, "message": "未指定保存路径"}

        try:
            prepared_files = []
            failed_files = []
            warnings = []

            for file_path in file_paths:
                meta = self._read_file_with_meta(
                    file_path,
                    sheet_mode=options['sheet_mode'],
                    target_sheet_name=options['target_sheet_name'],
                    text_format_mode=options['text_format_mode'],
                    text_columns=options['text_columns'],
                    load_data=True
                )

                if not meta.get("success"):
                    failed_files.append({
                        "path": file_path,
                        "name": os.path.basename(file_path),
                        "reason": "; ".join(meta.get("errors", [])) or "读取失败"
                    })
                    continue

                df = self._apply_column_mapping(meta["data"], options)
                df = self._apply_cleaning_rules(df, options)
                meta["data"] = df
                meta["row_count"] = len(df.index)

                if df.empty:
                    warnings.append(f"{os.path.basename(file_path)} 为空，已跳过")
                    continue

                prepared_files.append(meta)

            if failed_files and not options['allow_partial_success']:
                return {
                    "success": False,
                    "message": "存在读取失败的文件，请先处理后再合并",
                    "save_path": None,
                    "stats": self._build_merge_stats(file_paths, prepared_files, failed_files, 0),
                    "failed_files": failed_files,
                    "skipped_files": [],
                    "warnings": warnings
                }

            if not prepared_files:
                return {
                    "success": False,
                    "message": "没有可用于合并的数据，可能文件为空或读取失败",
                    "save_path": None,
                    "stats": self._build_merge_stats(file_paths, prepared_files, failed_files, 0),
                    "failed_files": failed_files,
                    "skipped_files": [],
                    "warnings": warnings
                }

            if options['merge_mode'] == 'single':
                base_columns = list(prepared_files[0]["data"].columns)
                aligned_dfs = self._apply_header_strategy(
                    [item["data"] for item in prepared_files],
                    options['header_strategy'],
                    base_columns
                )

                final_dfs = []
                for index, df in enumerate(aligned_dfs):
                    if options['add_source_column']:
                        source_name = prepared_files[index]["filename"]
                        if prepared_files[index].get("selected_sheet"):
                            source_name = f"{source_name} [{prepared_files[index]['selected_sheet']}]"
                        df = df.copy()
                        df['数据来源'] = source_name
                    final_dfs.append(df)

                merged_df = pd.concat(final_dfs, ignore_index=True, sort=False)
                if len(merged_df.index) > 1048576:
                    return {
                        "success": False,
                        "message": "合并后的总行数超过 Excel 单个 Sheet 上限（1048576 行），请减少文件数量或改用多 Sheet 合并",
                        "save_path": None,
                        "stats": self._build_merge_stats(file_paths, prepared_files, failed_files, len(merged_df.index)),
                        "failed_files": failed_files,
                        "skipped_files": [],
                        "warnings": warnings
                    }

                merged_df.to_excel(save_path, index=False, engine='openpyxl')
                total_rows_written = len(merged_df.index)

            elif options['merge_mode'] == 'multiple':
                used_sheet_names = set()
                total_rows_written = 0
                with pd.ExcelWriter(save_path, engine='openpyxl') as writer:
                    for item in prepared_files:
                        sheet_base_name = self._sanitize_sheet_name(item["filename"])
                        sheet_name = self._make_unique_sheet_name(sheet_base_name, used_sheet_names)
                        item["data"].to_excel(writer, sheet_name=sheet_name, index=False)
                        total_rows_written += len(item["data"].index)
            else:
                return {"success": False, "message": f"未知的合并模式: {options['merge_mode']}"}

            success_message = "合并成功"
            if failed_files:
                success_message += f"，其中 {len(failed_files)} 个文件读取失败"

            return {
                "success": True,
                "message": success_message + "！文件已保存至：\n" + save_path,
                "save_path": save_path,
                "stats": self._build_merge_stats(file_paths, prepared_files, failed_files, total_rows_written),
                "failed_files": failed_files,
                "skipped_files": [],
                "warnings": warnings
            }

        except ValueError as e:
            return {
                "success": False,
                "message": str(e),
                "save_path": None,
                "stats": self._build_merge_stats(file_paths, [], [], 0),
                "failed_files": [],
                "skipped_files": [],
                "warnings": []
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Merge error:\n{error_msg}")
            return {"success": False, "message": f"合并失败: {str(e)}"}

    def export_merge_report(self, report_data, save_path):
        """导出合并报告，支持 csv、xlsx、txt"""
        if not save_path:
            return {"success": False, "message": "未指定报告保存路径"}

        try:
            failed_files = report_data.get("failed_files", []) or []
            warnings = report_data.get("warnings", []) or []
            stats = report_data.get("stats", {}) or {}

            rows = []
            for item in failed_files:
                rows.append({
                    "类型": "失败文件",
                    "文件名": item.get("name", ""),
                    "文件路径": item.get("path", ""),
                    "说明": item.get("reason", "")
                })

            for warning in warnings:
                rows.append({
                    "类型": "警告",
                    "文件名": "",
                    "文件路径": "",
                    "说明": warning
                })

            if not rows:
                rows.append({
                    "类型": "提示",
                    "文件名": "",
                    "文件路径": "",
                    "说明": "当前没有失败文件或警告信息可导出"
                })

            report_df = pd.DataFrame(rows)
            save_ext = os.path.splitext(save_path)[1].lower()

            if save_ext == '.csv':
                report_df.to_csv(save_path, index=False, encoding='utf-8-sig')
            elif save_ext == '.txt':
                with open(save_path, 'w', encoding='utf-8') as file:
                    file.write("Excel 合并报告\n")
                    file.write(f"总文件数: {stats.get('total_files', 0)}\n")
                    file.write(f"成功文件数: {stats.get('success_files', 0)}\n")
                    file.write(f"失败文件数: {stats.get('failed_files', 0)}\n")
                    file.write(f"跳过文件数: {stats.get('skipped_files', 0)}\n")
                    file.write(f"写入总行数: {stats.get('total_rows_written', 0)}\n\n")
                    for row in rows:
                        file.write(f"[{row['类型']}] {row['文件名']} {row['说明']}\n")
            else:
                with pd.ExcelWriter(save_path, engine='openpyxl') as writer:
                    report_df.to_excel(writer, index=False, sheet_name='合并报告')
                    summary_df = pd.DataFrame([{
                        "总文件数": stats.get('total_files', 0),
                        "成功文件数": stats.get('success_files', 0),
                        "失败文件数": stats.get('failed_files', 0),
                        "跳过文件数": stats.get('skipped_files', 0),
                        "写入总行数": stats.get('total_rows_written', 0)
                    }])
                    summary_df.to_excel(writer, index=False, sheet_name='统计摘要')

            return {"success": True, "message": "报告导出成功！文件已保存至：\n" + save_path}
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Export merge report error:\n{error_msg}")
            return {"success": False, "message": f"报告导出失败: {str(e)}"}

    def get_sheets_and_columns(self, file_path, header_row=1):
        """获取 Excel 的所有 Sheet 及其列名"""
        try:
            if not os.path.exists(file_path):
                return {"success": False, "message": "文件不存在"}

            header_index = max(int(header_row or 1) - 1, 0)
            
            ext = os.path.splitext(file_path)[1].lower()
            if ext == '.csv':
                try:
                    cols = pd.read_csv(file_path, encoding='utf-8', nrows=0, header=header_index).columns.tolist()
                except UnicodeDecodeError:
                    cols = pd.read_csv(file_path, encoding='gbk', nrows=0, header=header_index).columns.tolist()
                return {"success": True, "sheets": [{"name": "CSV 数据", "columns": cols}]}
                
            elif ext in ['.xls', '.xlsx']:
                xl = pd.ExcelFile(file_path)
                sheets = []
                for sheet_name in xl.sheet_names:
                    df = xl.parse(sheet_name, nrows=0, header=header_index)
                    sheets.append({"name": sheet_name, "columns": df.columns.tolist()})
                return {"success": True, "sheets": sheets}
            else:
                return {"success": False, "message": f"不支持的文件格式: {ext}"}
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Read excel error:\n{error_msg}")
            return {"success": False, "message": f"读取失败: {str(e)}"}

    def preview_extract_data(self, file_path, sheet_name='', header_row=1, preview_rows=5):
        """预览列提取数据，便于确认表头行和字段内容"""
        try:
            if not os.path.exists(file_path):
                return {"success": False, "message": "文件不存在"}

            header_index = max(int(header_row or 1) - 1, 0)
            preview_rows = max(int(preview_rows or 5), 1)
            ext = os.path.splitext(file_path)[1].lower()

            if ext == '.csv':
                csv_config = self._detect_csv_config(file_path)
                df = pd.read_csv(
                    file_path,
                    encoding=csv_config["encoding"] or 'utf-8-sig',
                    sep=csv_config["delimiter"],
                    header=header_index,
                    nrows=preview_rows
                )
                actual_sheet_name = 'CSV 数据'
            elif ext in ['.xls', '.xlsx']:
                excel_file = pd.ExcelFile(file_path)
                actual_sheet_name = sheet_name if sheet_name in excel_file.sheet_names else excel_file.sheet_names[0]
                df = excel_file.parse(actual_sheet_name, header=header_index, nrows=preview_rows)
            else:
                return {"success": False, "message": "不支持的文件格式"}

            preview_records = df.fillna('').astype(str).to_dict(orient='records')
            return {
                "success": True,
                "message": "预览加载成功",
                "sheet_name": actual_sheet_name,
                "columns": df.columns.tolist(),
                "rows": preview_records
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Preview extract data error:\n{error_msg}")
            return {"success": False, "message": f"预览失败: {str(e)}"}

    def extract_columns(self, file_path, sheet_name, selected_columns, save_path, options=None):
        """提取指定的列并保存，Excel 场景优先保留原样式"""
        try:
            if not file_path or not save_path:
                return {"success": False, "message": "文件路径或保存路径不能为空"}
            if not selected_columns:
                return {"success": False, "message": "未选择任何列"}

            options = options or {}
            ext = os.path.splitext(file_path)[1].lower()
            save_ext = os.path.splitext(save_path)[1].lower()

            if ext == '.csv':
                try:
                    df = pd.read_csv(file_path, encoding='utf-8', usecols=selected_columns)
                except UnicodeDecodeError:
                    df = pd.read_csv(file_path, encoding='gbk', usecols=selected_columns)

                self._save_dataframe(df, save_path)
                return {
                    "success": True,
                    "message": "提取成功！文件已保存至：\n" + save_path,
                    "warnings": ["CSV 文件不包含 Excel 单元格样式，输出结果仅保留数据内容"]
                }

            if ext == '.xlsx':
                keep_other_sheets = bool(options.get('keep_other_sheets', False))
                header_row = int(options.get('header_row', 1) or 1)
                extract_result = self._extract_excel_columns_with_style(
                    file_path=file_path,
                    sheet_name=sheet_name,
                    selected_columns=selected_columns,
                    save_path=save_path,
                    header_row=header_row,
                    keep_other_sheets=keep_other_sheets
                )
                if extract_result["success"]:
                    return extract_result
                return extract_result

            if ext == '.xls':
                df = pd.read_excel(file_path, sheet_name=sheet_name, usecols=selected_columns)
                self._save_dataframe(df, save_path)
                return {
                    "success": True,
                    "message": "提取成功！文件已保存至：\n" + save_path,
                    "warnings": ["`.xls` 文件当前会转换为新的 Excel 文件输出，原始样式暂无法完整保留，建议先另存为 `.xlsx` 后再提取"]
                }

            return {"success": False, "message": "不支持的文件格式"}
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f"Extract columns error:\n{error_msg}")
            return {"success": False, "message": f"提取失败: {str(e)}"}

    def _normalize_merge_options(self, options=None):
        options = options or {}
        return {
            "merge_mode": options.get("merge_mode", "single"),
            "sheet_mode": options.get("sheet_mode", "first"),
            "target_sheet_name": (options.get("target_sheet_name") or "").strip(),
            "header_strategy": options.get("header_strategy", "first_file"),
            "column_mapping_mode": options.get("column_mapping_mode", "none"),
            "column_mapping": options.get("column_mapping", {}) or {},
            "target_columns": options.get("target_columns", []) or [],
            "add_source_column": bool(options.get("add_source_column", False)),
            "save_path": options.get("save_path"),
            "text_format_mode": options.get("text_format_mode", "none"),
            "text_columns": options.get("text_columns", []) or [],
            "remove_empty_rows": bool(options.get("remove_empty_rows", True)),
            "trim_spaces": bool(options.get("trim_spaces", False)),
            "deduplicate_mode": options.get("deduplicate_mode", "none"),
            "deduplicate_columns": options.get("deduplicate_columns", []) or [],
            "allow_partial_success": bool(options.get("allow_partial_success", True))
        }

    def _save_dataframe(self, df, save_path):
        save_ext = os.path.splitext(save_path)[1].lower()
        if save_ext == '.csv':
            df.to_csv(save_path, index=False, encoding='utf-8-sig')
        else:
            df.to_excel(save_path, index=False, engine='openpyxl')

    def _extract_excel_columns_with_style(self, file_path, sheet_name, selected_columns, save_path, header_row=1, keep_other_sheets=False):
        """基于原工作簿删除未选列，尽量保留样式、列宽、公式和其他工作表信息"""
        if header_row < 1:
            return {"success": False, "message": "表头行号必须大于等于 1"}

        save_ext = os.path.splitext(save_path)[1].lower()
        if save_ext == '.csv':
            return {"success": False, "message": "保留样式模式下，请将结果保存为 .xlsx 文件"}

        workbook = None
        try:
            workbook = openpyxl.load_workbook(file_path)
            if sheet_name not in workbook.sheetnames:
                return {"success": False, "message": f"找不到工作表: {sheet_name}"}

            worksheet = workbook[sheet_name]
            header_map = {}
            for column_index in range(1, worksheet.max_column + 1):
                header_value = worksheet.cell(row=header_row, column=column_index).value
                header_text = str(header_value).strip() if header_value is not None else ""
                if header_text and header_text not in header_map:
                    header_map[header_text] = column_index

            missing_columns = [column for column in selected_columns if column not in header_map]
            if missing_columns:
                return {"success": False, "message": f"以下列在工作表中不存在: {', '.join(missing_columns)}"}

            keep_indices = sorted(header_map[column] for column in selected_columns)

            if not keep_other_sheets:
                for other_sheet_name in list(workbook.sheetnames):
                    if other_sheet_name != sheet_name:
                        del workbook[other_sheet_name]

            for column_index in range(worksheet.max_column, 0, -1):
                if column_index not in keep_indices:
                    worksheet.delete_cols(column_index, 1)

            if worksheet.auto_filter and worksheet.max_column > 0 and worksheet.max_row >= header_row:
                end_column = openpyxl.utils.get_column_letter(worksheet.max_column)
                worksheet.auto_filter.ref = f"A{header_row}:{end_column}{worksheet.max_row}"

            workbook.save(save_path)
            return {
                "success": True,
                "message": "提取成功，已尽量保留原工作表样式！文件已保存至：\n" + save_path,
                "warnings": []
            }
        finally:
            if workbook is not None:
                workbook.close()

    def _build_merge_stats(self, file_paths, prepared_files, failed_files, total_rows_written):
        return {
            "total_files": len(file_paths),
            "success_files": len(prepared_files),
            "failed_files": len(failed_files),
            "skipped_files": max(len(file_paths) - len(prepared_files) - len(failed_files), 0),
            "total_rows_written": total_rows_written
        }

    def _detect_csv_config(self, file_path):
        encodings = ['utf-8-sig', 'utf-8', 'gb18030', 'gbk']
        delimiters = [',', ';', '\t', '|']

        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding, newline='') as file:
                    sample = file.read(4096)
                    if not sample:
                        return {"encoding": encoding, "delimiter": ',', "warnings": ["文件内容为空"]}

                    try:
                        dialect = csv.Sniffer().sniff(sample, delimiters=delimiters)
                        delimiter = dialect.delimiter
                    except csv.Error:
                        delimiter = ','

                    return {"encoding": encoding, "delimiter": delimiter, "warnings": []}
            except UnicodeDecodeError:
                continue
            except Exception:
                continue

        return {"encoding": None, "delimiter": ',', "warnings": ["未能自动识别 CSV 编码，已使用默认配置"]}

    def _resolve_sheet_name(self, sheet_names, sheet_mode, target_sheet_name):
        if not sheet_names:
            return None

        if sheet_mode == 'first':
            return sheet_names[0]
        if sheet_mode == 'by_name':
            return target_sheet_name if target_sheet_name in sheet_names else None
        return sheet_names[0]

    def _build_read_dtype(self, file_path, ext, selected_sheet, text_format_mode, text_columns, csv_config=None):
        if text_format_mode == 'all':
            return str
        if text_format_mode != 'specific' or not text_columns:
            return None

        try:
            if ext == '.csv':
                csv_config = csv_config or self._detect_csv_config(file_path)
                cols = pd.read_csv(
                    file_path,
                    encoding=csv_config["encoding"] or 'utf-8-sig',
                    sep=csv_config["delimiter"],
                    nrows=0
                ).columns.tolist()
            elif ext in ['.xls', '.xlsx']:
                cols = pd.read_excel(file_path, sheet_name=selected_sheet or 0, nrows=0).columns.tolist()
            else:
                return None

            return {col: str for col in text_columns if col in cols}
        except Exception:
            return None

    def _read_file_with_meta(self, file_path, sheet_mode='first', target_sheet_name='', text_format_mode='none', text_columns=None, load_data=True):
        if text_columns is None:
            text_columns = []

        meta = {
            "success": False,
            "path": file_path,
            "filename": os.path.basename(file_path),
            "file_type": None,
            "sheet_names": [],
            "selected_sheet": None,
            "columns": [],
            "column_count": 0,
            "row_count": 0,
            "encoding": None,
            "delimiter": None,
            "warnings": [],
            "errors": [],
            "data": None
        }

        try:
            if not os.path.exists(file_path):
                meta["errors"].append("文件不存在")
                return meta

            ext = os.path.splitext(file_path)[1].lower()
            meta["file_type"] = ext

            if ext == '.csv':
                csv_config = self._detect_csv_config(file_path)
                meta["encoding"] = csv_config["encoding"]
                meta["delimiter"] = csv_config["delimiter"]
                meta["sheet_names"] = ["CSV 数据"]
                meta["selected_sheet"] = "CSV 数据"
                meta["warnings"].extend(csv_config.get("warnings", []))

                read_dtype = self._build_read_dtype(
                    file_path,
                    ext,
                    None,
                    text_format_mode,
                    text_columns,
                    csv_config
                )
                df = pd.read_csv(
                    file_path,
                    encoding=csv_config["encoding"] or 'utf-8-sig',
                    sep=csv_config["delimiter"],
                    dtype=read_dtype
                ) if load_data else pd.read_csv(
                    file_path,
                    encoding=csv_config["encoding"] or 'utf-8-sig',
                    sep=csv_config["delimiter"],
                    dtype=read_dtype,
                    nrows=0
                )
            elif ext in ['.xls', '.xlsx']:
                xl = pd.ExcelFile(file_path)
                meta["sheet_names"] = xl.sheet_names
                selected_sheet = self._resolve_sheet_name(xl.sheet_names, sheet_mode, target_sheet_name)
                meta["selected_sheet"] = selected_sheet

                if sheet_mode == 'by_name' and not selected_sheet:
                    meta["errors"].append(f"未找到指定工作表: {target_sheet_name}")
                    return meta

                read_dtype = self._build_read_dtype(
                    file_path,
                    ext,
                    selected_sheet,
                    text_format_mode,
                    text_columns
                )
                df = pd.read_excel(
                    file_path,
                    sheet_name=selected_sheet or 0,
                    dtype=read_dtype
                ) if load_data else pd.read_excel(
                    file_path,
                    sheet_name=selected_sheet or 0,
                    dtype=read_dtype,
                    nrows=0
                )
            else:
                meta["errors"].append(f"不支持的文件格式: {ext}")
                return meta

            meta["data"] = df if load_data else None
            meta["columns"] = df.columns.tolist()
            meta["column_count"] = len(meta["columns"])
            meta["row_count"] = len(df.index) if load_data else 0
            meta["success"] = True

            if load_data and df.empty:
                meta["warnings"].append("文件中没有可合并的数据行")

            return meta
        except Exception as e:
            meta["errors"].append(str(e))
            return meta

    def _apply_cleaning_rules(self, df, options):
        result = df.copy()

        if options.get("trim_spaces"):
            result = result.applymap(lambda value: value.strip() if isinstance(value, str) else value)

        if options.get("remove_empty_rows", True):
            result = result.dropna(how='all')

        deduplicate_mode = options.get("deduplicate_mode", "none")
        if deduplicate_mode == 'all':
            result = result.drop_duplicates()
        elif deduplicate_mode == 'specific':
            deduplicate_columns = [col for col in options.get("deduplicate_columns", []) if col in result.columns]
            if deduplicate_columns:
                result = result.drop_duplicates(subset=deduplicate_columns)

        return result

    def _apply_column_mapping(self, df, options):
        mapping_mode = options.get("column_mapping_mode", "none")
        if mapping_mode != 'manual':
            return df.copy()

        mapping = options.get("column_mapping", {}) or {}
        target_columns = options.get("target_columns", []) or list(mapping.keys())
        if not mapping or not target_columns:
            return df.copy()

        mapped_data = {}
        for target_column in target_columns:
            source_columns = mapping.get(target_column, [])
            if isinstance(source_columns, str):
                source_columns = [source_columns]

            source_columns = [col for col in source_columns if col]
            series = None
            for source_column in source_columns:
                if source_column not in df.columns:
                    continue
                current_series = df[source_column]
                if series is None:
                    series = current_series.copy()
                else:
                    series = series.combine_first(current_series)

            if series is None:
                mapped_data[target_column] = pd.Series([None] * len(df.index), index=df.index)
            else:
                mapped_data[target_column] = series

        return pd.DataFrame(mapped_data, index=df.index)

    def _apply_header_strategy(self, dataframes, strategy, base_columns):
        if not dataframes:
            return []

        if strategy == 'strict':
            expected = list(base_columns)
            for index, df in enumerate(dataframes[1:], start=2):
                if list(df.columns) != expected:
                    raise ValueError(f"第 {index} 个文件的表头与第一个文件不一致，严格模式下无法合并")
            return [df.copy() for df in dataframes]

        if strategy == 'first_file':
            return [df.reindex(columns=base_columns) for df in dataframes]

        if strategy == 'intersection':
            common_columns = list(base_columns)
            for df in dataframes[1:]:
                common_columns = [col for col in common_columns if col in df.columns]
            if not common_columns:
                raise ValueError("交集合并后没有可保留的公共列")
            return [df.reindex(columns=common_columns) for df in dataframes]

        if strategy == 'union':
            union_columns = list(base_columns)
            for df in dataframes[1:]:
                for col in df.columns:
                    if col not in union_columns:
                        union_columns.append(col)
            return [df.reindex(columns=union_columns) for df in dataframes]

        raise ValueError(f"未知的表头策略: {strategy}")

    def _read_file(self, file_path, text_format_mode='none', text_columns=None):
        """兼容旧逻辑，读取 CSV 或 Excel 数据"""
        meta = self._read_file_with_meta(
            file_path,
            sheet_mode='first',
            target_sheet_name='',
            text_format_mode=text_format_mode,
            text_columns=text_columns,
            load_data=True
        )
        return meta.get("data") if meta.get("success") else None

    def _split_dataframe_to_files(self, df, base_name, output_dir, split_mode, split_params, naming_template, create_subfolder, exist_strategy, output_ext, date_str, sheet_name='Sheet1'):
        working_df = df.dropna(how='all').reset_index(drop=True)
        if working_df.empty:
            return {"success": False, "message": "没有找到可拆分的数据。"}

        created_count = 0

        if split_mode == 'rows':
            try:
                chunk_size = int(split_params)
            except (TypeError, ValueError):
                return {"success": False, "message": "每份行数必须为大于等于 1 的整数"}

            if chunk_size < 1:
                return {"success": False, "message": "每份行数必须大于等于 1"}

            for index, start in enumerate(range(0, len(working_df), chunk_size), start=1):
                chunk = working_df.iloc[start:start + chunk_size]
                suffix = f"part_{index}"
                out_path = self._build_split_output_path(
                    output_dir=output_dir,
                    suffix=suffix,
                    create_subfolder=create_subfolder,
                    base_name=base_name,
                    naming_template=naming_template,
                    date_str=date_str,
                    output_ext=output_ext,
                    exist_strategy=exist_strategy
                )
                if not out_path:
                    continue

                self._write_split_dataframe(chunk, out_path, output_ext, sheet_name)
                created_count += 1

            return {"success": True, "created_count": created_count}

        if split_mode == 'columns':
            selected_columns = list(split_params or [])
            if not selected_columns:
                return {"success": False, "message": "请至少选择一列作为拆分依据"}

            missing_columns = [col for col in selected_columns if col not in working_df.columns]
            if missing_columns:
                return {"success": False, "message": f"以下列在数据中不存在: {', '.join(map(str, missing_columns))}"}

            group_keys = working_df[selected_columns].fillna('空').astype(str)
            grouped = working_df.groupby([group_keys[col] for col in selected_columns], sort=False, dropna=False)

            for group_name, group in grouped:
                suffix = self._stringify_split_suffix(group_name)
                out_path = self._build_split_output_path(
                    output_dir=output_dir,
                    suffix=suffix,
                    create_subfolder=create_subfolder,
                    base_name=base_name,
                    naming_template=naming_template,
                    date_str=date_str,
                    output_ext=output_ext,
                    exist_strategy=exist_strategy
                )
                if not out_path:
                    continue

                self._write_split_dataframe(group, out_path, output_ext, sheet_name)
                created_count += 1

            return {"success": True, "created_count": created_count}

        return {"success": False, "message": f"不支持的拆分方式: {split_mode}"}

    def _write_split_dataframe(self, df, out_path, output_ext, sheet_name):
        if output_ext == '.csv':
            df.to_csv(out_path, index=False, encoding='utf-8-sig')
            return

        safe_sheet_name = self._sanitize_sheet_name(sheet_name or os.path.basename(out_path))
        with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name=safe_sheet_name)

    def _build_split_output_path(self, output_dir, suffix, create_subfolder, base_name, naming_template, date_str, output_ext, exist_strategy):
        safe_suffix = self._sanitize_path_component(suffix, default='空值')
        out_name_base = self._render_split_file_name(naming_template, base_name, safe_suffix, date_str)

        folder_path = os.path.join(output_dir, safe_suffix) if create_subfolder else output_dir
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)

        out_path = os.path.join(folder_path, f"{out_name_base}{output_ext}")
        if not os.path.exists(out_path):
            return out_path

        if exist_strategy == 'skip':
            return None

        if exist_strategy == 'rename':
            counter = 1
            while True:
                candidate = os.path.join(folder_path, f"{out_name_base}_{counter}{output_ext}")
                if not os.path.exists(candidate):
                    return candidate
                counter += 1

        return out_path

    def _render_split_file_name(self, naming_template, base_name, suffix, date_str):
        rendered = naming_template.replace('{base_name}', base_name).replace('{suffix}', suffix).replace('{date}', date_str)
        return self._sanitize_path_component(rendered, default='拆分结果')

    def _stringify_split_suffix(self, group_name):
        if isinstance(group_name, tuple):
            values = [str(item).strip() if str(item).strip() else '空' for item in group_name]
            return "_".join(values)

        text = str(group_name).strip()
        return text or '空'

    def _sanitize_path_component(self, value, default='未命名'):
        text = str(value or '').strip()
        for char in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
            text = text.replace(char, '_')

        text = text.rstrip(' .')
        text = '_'.join(part for part in text.splitlines() if part.strip())
        text = text[:120].strip()
        return text or default

    def _sanitize_sheet_name(self, filename):
        """清理并截断 Sheet 名称以符合 Excel 规范"""
        name = os.path.splitext(filename)[0]
        # Excel sheet 名称不能包含的字符
        invalid_chars = ['[', ']', ':', '*', '?', '/', '\\']
        for char in invalid_chars:
            name = name.replace(char, '_')

        name = name.strip().strip("'")
        if not name:
            name = "Sheet"

        return name[:31]

    def _make_unique_sheet_name(self, base_name, used_names):
        """为多 Sheet 合并生成唯一的工作表名称"""
        base_name = (base_name or "Sheet")[:31]
        candidate = base_name
        counter = 1

        while candidate in used_names:
            suffix = f"_{counter}"
            candidate = f"{base_name[:31 - len(suffix)]}{suffix}"
            counter += 1

        used_names.add(candidate)
        return candidate
