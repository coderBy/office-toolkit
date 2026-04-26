import base64
import math
import os
import re
import subprocess
import sys
import traceback
from io import BytesIO
from api.image_api_extra import ImageApiExtraMixin

try:
    import webview
except ImportError:
    webview = None


def _get_app_root():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


class ImageApi(ImageApiExtraMixin):
    IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.webp'}

    def __init__(self):
        self._ensure_vendor_path()

    def get_info(self):
        return 'Image Tool API is ready'

    def select_image_file(self):
        """选择单个图片文件"""
        try:
            window = self._get_webview_window()
            file_types = ('Image Files (*.png;*.jpg;*.jpeg;*.bmp;*.webp)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=file_types
            )
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f'Error selecting image file: {e}')
            return None

    def select_image_files(self):
        """选择多个图片文件"""
        try:
            window = self._get_webview_window()
            file_types = ('Image Files (*.png;*.jpg;*.jpeg;*.bmp;*.webp)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN,
                allow_multiple=True,
                file_types=file_types
            )
            return list(result) if result else []
        except Exception as e:
            print(f'Error selecting image files: {e}')
            return []

    def select_output_directory(self):
        """选择输出目录"""
        try:
            window = self._get_webview_window()
            result = window.create_file_dialog(
                webview.FOLDER_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.FOLDER
            )
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f'Error selecting output directory: {e}')
            return None

    def open_in_explorer(self, target_path):
        """在系统文件管理器中打开文件或目录"""
        try:
            if not target_path or not os.path.exists(target_path):
                return {'success': False, 'message': '目标路径不存在'}

            if sys.platform.startswith('win'):
                os.startfile(target_path)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', target_path])
            else:
                subprocess.Popen(['xdg-open', target_path])

            return {'success': True, 'message': '已打开目标位置'}
        except Exception as e:
            return {'success': False, 'message': f'打开失败: {str(e)}'}

    def inspect_images(self, file_paths):
        """读取图片基础信息"""
        try:
            Image = self._require_pillow()['Image']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}

            items = []
            valid_count = 0
            total_size = 0
            total_pixels = 0

            for path in normalized_paths:
                if not path or not os.path.exists(path):
                    items.append({
                        'path': path,
                        'name': os.path.basename(path) if path else '',
                        'valid': False,
                        'message': '文件不存在'
                    })
                    continue

                try:
                    with Image.open(path) as image:
                        width, height = image.size
                        frame_count = getattr(image, 'n_frames', 1) or 1
                        file_size = os.path.getsize(path)
                        image_format = self._normalize_format_name(image.format or self._path_format(path))
                        has_alpha = self._image_has_alpha(image)
                        total_size += file_size
                        total_pixels += width * height
                        valid_count += 1
                        items.append({
                            'path': path,
                            'name': os.path.basename(path),
                            'valid': True,
                            'message': '可用',
                            'width': int(width),
                            'height': int(height),
                            'format': image_format,
                            'mode': image.mode,
                            'file_size': file_size,
                            'frame_count': int(frame_count),
                            'has_alpha': has_alpha,
                            'aspect_ratio': self._format_ratio(width, height)
                        })
                except Exception as image_error:
                    items.append({
                        'path': path,
                        'name': os.path.basename(path),
                        'valid': False,
                        'message': f'读取失败: {str(image_error)}'
                    })

            return {
                'success': True,
                'message': '图片信息读取完成',
                'items': items,
                'summary': {
                    'total_files': len(items),
                    'valid_files': valid_count,
                    'invalid_files': len(items) - valid_count,
                    'total_size': total_size,
                    'total_pixels': total_pixels
                }
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Inspect images error:\n{error_msg}')
            return {'success': False, 'message': f'读取图片信息失败: {str(e)}'}

    def get_image_preview(self, file_path, max_side=1600):
        """读取单张图片预览，返回前端可直接显示的 data URL"""
        try:
            deps = self._require_pillow()
            Image = deps['Image']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': '图片文件不存在'}

            try:
                max_side = int(max_side or 1600)
            except (TypeError, ValueError):
                return {'success': False, 'message': '预览尺寸必须为整数'}
            max_side = max(200, min(max_side, 4096))

            with Image.open(file_path) as source_image:
                working = self._prepare_preview_image(source_image, max_side, Image)
                try:
                    item = self._build_preview_item(file_path, working, source_image)
                    return {
                        'success': True,
                        'message': '图片预览读取完成',
                        'item': item
                    }
                finally:
                    working.close()
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Get image preview error:\n{error_msg}')
            return {'success': False, 'message': f'读取图片预览失败: {str(e)}'}

    def get_image_previews(self, file_paths, max_side=1200, limit=9):
        """批量读取图片预览，供前端画布实时预览使用"""
        try:
            deps = self._require_pillow()
            Image = deps['Image']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}

            try:
                max_side = int(max_side or 1200)
                limit = int(limit or 9)
            except (TypeError, ValueError):
                return {'success': False, 'message': '预览参数必须为整数'}

            max_side = max(200, min(max_side, 4096))
            limit = max(1, min(limit, 20))

            items = []
            failed_items = []
            for path in normalized_paths[:limit]:
                if not path or not os.path.exists(path):
                    failed_items.append({
                        'path': path,
                        'name': os.path.basename(path) if path else '',
                        'message': '文件不存在'
                    })
                    continue

                try:
                    with Image.open(path) as source_image:
                        working = self._prepare_preview_image(source_image, max_side, Image)
                        try:
                            items.append(self._build_preview_item(path, working, source_image))
                        finally:
                            working.close()
                except Exception as image_error:
                    failed_items.append({
                        'path': path,
                        'name': os.path.basename(path),
                        'message': str(image_error)
                    })

            return {
                'success': True,
                'message': f'已读取 {len(items)} 张图片预览',
                'items': items,
                'failed_items': failed_items,
                'summary': {
                    'requested_count': min(len(normalized_paths), limit),
                    'preview_count': len(items),
                    'failed_count': len(failed_items)
                }
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Get image previews error:\n{error_msg}')
            return {'success': False, 'message': f'批量读取图片预览失败: {str(e)}'}

    def split_image(self, file_path, output_dir, options=None):
        """按宽度、按高度或按均分数量拆分图片"""
        options = options or {}

        try:
            deps = self._require_pillow()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': '图片文件不存在'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            split_mode = str(options.get('split_mode', 'equal') or 'equal').lower()
            split_axis = str(options.get('split_axis', 'height') or 'height').lower()
            if split_mode not in ['equal', 'size']:
                return {'success': False, 'message': '拆分模式仅支持 equal 或 size'}
            if split_axis not in ['width', 'height']:
                return {'success': False, 'message': '拆分方向仅支持 width 或 height'}

            try:
                split_count = int(options.get('split_count', 2) or 2)
            except (TypeError, ValueError):
                return {'success': False, 'message': '均分数量必须为整数'}
            if split_count < 2:
                return {'success': False, 'message': '均分数量至少为 2'}

            try:
                segment_size = int(options.get('segment_size', 1000) or 1000)
            except (TypeError, ValueError):
                return {'success': False, 'message': '拆分尺寸必须为整数'}
            if segment_size <= 0:
                return {'success': False, 'message': '拆分尺寸必须大于 0'}

            output_format = self._normalize_target_format(options.get('output_format', 'same'))
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            naming_template = str(
                options.get('naming_template', '{image_name}_{axis}_{index}') or '{image_name}_{axis}_{index}'
            ).strip()
            create_subfolder = bool(options.get('create_subfolder', True))
            keep_remainder = bool(options.get('keep_remainder', True))
            quality = self._normalize_quality(options.get('quality', 90), 90)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))

            image_name = os.path.splitext(os.path.basename(file_path))[0]
            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, self._sanitize_filename(f'{image_name}_split'))
            os.makedirs(target_dir, exist_ok=True)

            with Image.open(file_path) as source_image:
                working = ImageOps.exif_transpose(source_image)
                total_length = working.width if split_axis == 'width' else working.height
                if total_length <= 1:
                    return {'success': False, 'message': '图片尺寸过小，无法拆分'}

                ranges = self._build_split_ranges(
                    total_length=total_length,
                    split_mode=split_mode,
                    split_count=split_count,
                    segment_size=segment_size,
                    keep_remainder=keep_remainder
                )
                if not ranges:
                    return {'success': False, 'message': '未生成有效的拆分区间，请检查配置'}

                source_format = self._normalize_target_format(source_image.format or self._path_format(file_path))
                resolved_format = self._resolve_output_format(output_format, source_format)
                created_files = []
                skipped_parts = []

                for index, (start_px, end_px) in enumerate(ranges, start=1):
                    if split_axis == 'width':
                        box = (start_px, 0, end_px, working.height)
                    else:
                        box = (0, start_px, working.width, end_px)

                    segment = working.crop(box)
                    try:
                        base_name = naming_template.format(
                            image_name=image_name,
                            axis=split_axis,
                            index=str(index).zfill(len(str(len(ranges)))),
                            start_px=start_px,
                            end_px=end_px - 1,
                            width=segment.width,
                            height=segment.height
                        )
                        file_name = self._sanitize_filename(base_name) or f'{image_name}_{index}'
                        output_path = os.path.join(
                            target_dir,
                            f'{file_name}.{self._format_to_extension(resolved_format)}'
                        )
                        final_path = self._resolve_output_path(output_path, exist_strategy)
                        if final_path is None:
                            skipped_parts.append(index)
                            continue

                        self._save_image(
                            segment,
                            final_path,
                            resolved_format,
                            quality=quality,
                            background_color=background_color,
                            keep_metadata=True,
                            source_info=source_image.info
                        )
                        created_files.append({
                            'index': index,
                            'start_px': start_px,
                            'end_px': end_px - 1,
                            'width': segment.width,
                            'height': segment.height,
                            'save_path': final_path
                        })
                    finally:
                        segment.close()

            return {
                'success': True,
                'message': f'拆分完成，共生成 {len(created_files)} 张图片',
                'output_dir': target_dir,
                'created_count': len(created_files),
                'skipped_count': len(skipped_parts),
                'created_files': created_files,
                'split_axis': split_axis,
                'output_format': resolved_format
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Split image error:\n{error_msg}')
            return {'success': False, 'message': f'图片拆分失败: {str(e)}'}

    def convert_images(self, file_paths, output_dir, options=None):
        """批量转换图片格式"""
        options = options or {}

        try:
            deps = self._require_pillow()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            target_format = self._normalize_target_format(options.get('target_format', 'png'), allow_same=False)
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            create_subfolder = bool(options.get('create_subfolder', True))
            output_name_template = str(
                options.get('output_name_template', '{image_name}_converted') or '{image_name}_converted'
            ).strip()
            quality = self._normalize_quality(options.get('quality', 90), 90)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            keep_metadata = bool(options.get('keep_metadata', True))

            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, self._sanitize_filename(f'image_convert_{target_format.lower()}'))
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []

            for path in normalized_paths:
                if not path or not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path) if path else '', 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        base_name = output_name_template.format(
                            image_name=image_name,
                            original_format=self._normalize_format_name(source_image.format or self._path_format(path))
                        )
                        file_name = self._sanitize_filename(base_name) or f'{image_name}_converted'
                        output_path = os.path.join(
                            target_dir,
                            f'{file_name}.{self._format_to_extension(target_format)}'
                        )
                        final_path = self._resolve_output_path(output_path, exist_strategy)
                        if final_path is None:
                            skipped_files.append(os.path.basename(path))
                            continue

                        self._save_image(
                            working,
                            final_path,
                            target_format,
                            quality=quality,
                            background_color=background_color,
                            keep_metadata=keep_metadata,
                            source_info=source_image.info
                        )
                        created_files.append({
                            'name': os.path.basename(path),
                            'save_path': final_path,
                            'width': working.width,
                            'height': working.height,
                            'format': target_format
                        })
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            return self._build_batch_result(
                action_name='格式转换',
                output_dir=target_dir,
                created_files=created_files,
                skipped_files=skipped_files,
                failed_files=failed_files
            )
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Convert images error:\n{error_msg}')
            return {'success': False, 'message': f'图片格式转换失败: {str(e)}'}

    def compress_images(self, file_paths, output_dir, options=None):
        """批量压缩图片"""
        options = options or {}

        try:
            deps = self._require_pillow()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            target_format = self._normalize_target_format(options.get('target_format', 'same'))
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            create_subfolder = bool(options.get('create_subfolder', True))
            output_name_template = str(
                options.get('output_name_template', '{image_name}_compressed') or '{image_name}_compressed'
            ).strip()
            quality = self._normalize_quality(options.get('quality', 82), 82)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            keep_metadata = not bool(options.get('strip_metadata', True))
            optimize = bool(options.get('optimize', True))

            try:
                max_width = int(options.get('max_width', 0) or 0)
                max_height = int(options.get('max_height', 0) or 0)
            except (TypeError, ValueError):
                return {'success': False, 'message': '最大宽高必须为整数'}
            if max_width < 0 or max_height < 0:
                return {'success': False, 'message': '最大宽高不能为负数'}

            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, 'image_compress')
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []
            total_before = 0
            total_after = 0

            for path in normalized_paths:
                if not path or not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path) if path else '', 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                original_size = os.path.getsize(path)
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        processed = working.copy()
                        try:
                            if max_width > 0 or max_height > 0:
                                limit_width = max_width or processed.width
                                limit_height = max_height or processed.height
                                processed.thumbnail((limit_width, limit_height), self._resample_mode(Image))

                            source_format = self._normalize_target_format(
                                source_image.format or self._path_format(path)
                            )
                            resolved_format = self._resolve_output_format(target_format, source_format)
                            base_name = output_name_template.format(
                                image_name=image_name,
                                original_format=self._normalize_format_name(source_format)
                            )
                            file_name = self._sanitize_filename(base_name) or f'{image_name}_compressed'
                            output_path = os.path.join(
                                target_dir,
                                f'{file_name}.{self._format_to_extension(resolved_format)}'
                            )
                            final_path = self._resolve_output_path(output_path, exist_strategy)
                            if final_path is None:
                                skipped_files.append(os.path.basename(path))
                                continue

                            self._save_image(
                                processed,
                                final_path,
                                resolved_format,
                                quality=quality,
                                background_color=background_color,
                                keep_metadata=keep_metadata,
                                source_info=source_image.info,
                                optimize=optimize
                            )
                            saved_size = os.path.getsize(final_path)
                            total_before += original_size
                            total_after += saved_size
                            created_files.append({
                                'name': os.path.basename(path),
                                'save_path': final_path,
                                'width': processed.width,
                                'height': processed.height,
                                'original_size': original_size,
                                'saved_size': saved_size,
                                'reduction_ratio': self._calculate_reduction_ratio(original_size, saved_size),
                                'format': resolved_format
                            })
                        finally:
                            processed.close()
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            result = self._build_batch_result(
                action_name='图片压缩',
                output_dir=target_dir,
                created_files=created_files,
                skipped_files=skipped_files,
                failed_files=failed_files
            )
            if result.get('success'):
                result['total_before_size'] = total_before
                result['total_after_size'] = total_after
                result['saved_bytes'] = max(total_before - total_after, 0)
            return result
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Compress images error:\n{error_msg}')
            return {'success': False, 'message': f'图片压缩失败: {str(e)}'}

    def resize_images(self, file_paths, output_dir, options=None):
        """批量调整图片尺寸"""
        options = options or {}

        try:
            deps = self._require_pillow()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            resize_mode = str(options.get('resize_mode', 'contain') or 'contain').lower()
            if resize_mode not in ['contain', 'cover', 'stretch']:
                return {'success': False, 'message': '缩放模式仅支持 contain、cover、stretch'}

            try:
                target_width = int(options.get('target_width', 0) or 0)
                target_height = int(options.get('target_height', 0) or 0)
            except (TypeError, ValueError):
                return {'success': False, 'message': '目标宽高必须为整数'}
            if target_width <= 0 or target_height <= 0:
                return {'success': False, 'message': '目标宽高必须大于 0'}

            allow_enlarge = bool(options.get('allow_enlarge', False))
            target_format = self._normalize_target_format(options.get('output_format', 'same'))
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            create_subfolder = bool(options.get('create_subfolder', True))
            output_name_template = str(
                options.get('output_name_template', '{image_name}_{width}x{height}') or '{image_name}_{width}x{height}'
            ).strip()
            quality = self._normalize_quality(options.get('quality', 90), 90)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            keep_metadata = bool(options.get('keep_metadata', True))

            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, self._sanitize_filename(f'image_resize_{target_width}x{target_height}'))
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []

            for path in normalized_paths:
                if not path or not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path) if path else '', 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        source_format = self._normalize_target_format(source_image.format or self._path_format(path))
                        resolved_format = self._resolve_output_format(target_format, source_format)
                        resized = self._resize_image(
                            working,
                            target_width=target_width,
                            target_height=target_height,
                            resize_mode=resize_mode,
                            allow_enlarge=allow_enlarge,
                            background_color=background_color,
                            Image=Image,
                            ImageOps=ImageOps
                        )
                        try:
                            base_name = output_name_template.format(
                                image_name=image_name,
                                width=target_width,
                                height=target_height,
                                mode=resize_mode
                            )
                            file_name = self._sanitize_filename(base_name) or f'{image_name}_{target_width}x{target_height}'
                            output_path = os.path.join(
                                target_dir,
                                f'{file_name}.{self._format_to_extension(resolved_format)}'
                            )
                            final_path = self._resolve_output_path(output_path, exist_strategy)
                            if final_path is None:
                                skipped_files.append(os.path.basename(path))
                                continue

                            self._save_image(
                                resized,
                                final_path,
                                resolved_format,
                                quality=quality,
                                background_color=background_color,
                                keep_metadata=keep_metadata,
                                source_info=source_image.info
                            )
                            created_files.append({
                                'name': os.path.basename(path),
                                'save_path': final_path,
                                'width': resized.width,
                                'height': resized.height,
                                'format': resolved_format,
                                'resize_mode': resize_mode
                            })
                        finally:
                            resized.close()
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            return self._build_batch_result(
                action_name='尺寸调整',
                output_dir=target_dir,
                created_files=created_files,
                skipped_files=skipped_files,
                failed_files=failed_files
            )
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Resize images error:\n{error_msg}')
            return {'success': False, 'message': f'图片尺寸调整失败: {str(e)}'}

    def _get_webview_window(self):
        if webview is None:
            raise RuntimeError('缺少 pywebview 依赖，请先安装 pywebview')
        if not getattr(webview, 'windows', None):
            raise RuntimeError('当前没有可用的桌面窗口实例')
        return webview.windows[0]

    def _ensure_vendor_path(self):
        vendor_path = os.path.join(_get_app_root(), '.tmp_pdf_vendor')
        if os.path.isdir(vendor_path) and vendor_path not in sys.path:
            sys.path.insert(0, vendor_path)

    def _require_pillow(self):
        self._ensure_vendor_path()
        try:
            from PIL import Image, ImageOps
            return {'Image': Image, 'ImageOps': ImageOps}
        except ImportError as exc:
            raise RuntimeError('缺少 Pillow 依赖，请先安装 Pillow') from exc

    def _normalize_file_paths(self, file_paths):
        if not file_paths:
            return []
        if isinstance(file_paths, str):
            return [file_paths]
        if isinstance(file_paths, (list, tuple, set)):
            return [str(path) for path in file_paths if str(path).strip()]
        return []

    def _normalize_target_format(self, value, allow_same=True):
        format_text = str(value or 'same').strip().upper()
        if format_text == 'JPG':
            format_text = 'JPEG'
        if allow_same and format_text == 'SAME':
            return 'SAME'
        if format_text not in ['PNG', 'JPEG', 'WEBP', 'BMP']:
            raise ValueError('输出格式仅支持 same、png、jpg、webp、bmp')
        return format_text

    def _resolve_output_format(self, output_format, source_format):
        if output_format == 'SAME':
            return source_format if source_format in ['PNG', 'JPEG', 'WEBP', 'BMP'] else 'PNG'
        return output_format

    def _normalize_format_name(self, value):
        if not value:
            return 'UNKNOWN'
        return self._normalize_target_format(value, allow_same=False)

    def _path_format(self, path):
        ext = os.path.splitext(path or '')[1].lower()
        if ext in ['.jpg', '.jpeg']:
            return 'JPEG'
        if ext == '.png':
            return 'PNG'
        if ext == '.webp':
            return 'WEBP'
        if ext == '.bmp':
            return 'BMP'
        return 'PNG'

    def _format_to_extension(self, image_format):
        image_format = str(image_format or 'PNG').upper()
        if image_format == 'JPEG':
            return 'jpg'
        return image_format.lower()

    def _normalize_quality(self, value, default_value):
        try:
            quality = int(value or default_value)
        except (TypeError, ValueError) as exc:
            raise ValueError('图片质量必须为整数') from exc
        if quality < 30 or quality > 100:
            raise ValueError('图片质量需在 30 到 100 之间')
        return quality

    def _build_split_ranges(self, total_length, split_mode, split_count, segment_size, keep_remainder):
        if split_mode == 'equal':
            ranges = []
            base = total_length // split_count
            remainder = total_length % split_count
            start = 0
            for index in range(split_count):
                current_size = base + (1 if index < remainder else 0)
                end = start + current_size
                if end > start:
                    ranges.append((start, end))
                start = end
            return ranges

        if keep_remainder:
            count = math.ceil(total_length / segment_size)
        else:
            count = total_length // segment_size

        ranges = []
        for index in range(count):
            start = index * segment_size
            end = min(start + segment_size, total_length)
            if end - start < segment_size and not keep_remainder:
                continue
            if end > start:
                ranges.append((start, end))
        return ranges

    def _save_image(
        self,
        image,
        output_path,
        image_format,
        quality,
        background_color,
        keep_metadata,
        source_info=None,
        optimize=True
    ):
        source_info = source_info or {}
        save_format = str(image_format or 'PNG').upper()
        image_to_save = image
        should_close = False

        if save_format in ['JPEG', 'BMP']:
            image_to_save = self._flatten_if_needed(image, background_color)
            should_close = image_to_save is not image
        elif image.mode not in ['RGB', 'RGBA', 'L']:
            image_to_save = image.convert('RGBA' if self._image_has_alpha(image) else 'RGB')
            should_close = True

        save_kwargs = {'format': save_format}
        if save_format == 'PNG':
            save_kwargs['optimize'] = optimize
            save_kwargs['compress_level'] = 9
        elif save_format in ['JPEG', 'WEBP']:
            save_kwargs['quality'] = quality
            save_kwargs['optimize'] = optimize
        if keep_metadata and source_info.get('icc_profile'):
            save_kwargs['icc_profile'] = source_info.get('icc_profile')
        if keep_metadata and source_info.get('exif') and save_format in ['JPEG', 'WEBP']:
            save_kwargs['exif'] = source_info.get('exif')

        try:
            image_to_save.save(output_path, **save_kwargs)
        finally:
            if should_close:
                image_to_save.close()

    def _flatten_if_needed(self, image, background_color):
        if image.mode in ['RGB', 'L']:
            return image
        Image = self._require_pillow()['Image']
        rgba_image = image.convert('RGBA')
        background = background_color
        if len(background) == 3:
            background = (*background, 255)
        canvas = Image.new('RGBA', rgba_image.size, background)
        canvas.alpha_composite(rgba_image)
        flattened = canvas.convert('RGB')
        canvas.close()
        if rgba_image is not image:
            rgba_image.close()
        return flattened

    def _resize_image(self, image, target_width, target_height, resize_mode, allow_enlarge, background_color, Image, ImageOps):
        working = image.copy()
        if not allow_enlarge and working.width <= target_width and working.height <= target_height:
            background_mode = 'RGBA' if self._image_has_alpha(working) else 'RGB'
            background_value = background_color if background_mode == 'RGB' else (*background_color[:3], 255)
            result = Image.new(background_mode, (target_width, target_height), background_value)
            offset_x = max((target_width - working.width) // 2, 0)
            offset_y = max((target_height - working.height) // 2, 0)
            result.paste(working, (offset_x, offset_y), working if self._image_has_alpha(working) else None)
            working.close()
            return result

        if resize_mode == 'stretch':
            resized = working.resize((target_width, target_height), self._resample_mode(Image))
            working.close()
            return resized

        if resize_mode == 'cover':
            resized = ImageOps.fit(working, (target_width, target_height), method=self._resample_mode(Image), centering=(0.5, 0.5))
            working.close()
            return resized

        contained = ImageOps.contain(working, (target_width, target_height), method=self._resample_mode(Image))
        working.close()
        if contained.width == target_width and contained.height == target_height:
            return contained

        background_mode = 'RGBA' if self._image_has_alpha(contained) else 'RGB'
        background_value = background_color if background_mode == 'RGB' else (*background_color[:3], 255)
        result = Image.new(background_mode, (target_width, target_height), background_value)
        offset_x = max((target_width - contained.width) // 2, 0)
        offset_y = max((target_height - contained.height) // 2, 0)
        result.paste(contained, (offset_x, offset_y), contained if self._image_has_alpha(contained) else None)
        contained.close()
        return result

    def _resample_mode(self, Image):
        if hasattr(Image, 'Resampling'):
            return Image.Resampling.LANCZOS
        return Image.LANCZOS

    def _prepare_preview_image(self, source_image, max_side, Image):
        deps = self._require_pillow()
        ImageOps = deps['ImageOps']
        working = ImageOps.exif_transpose(source_image)
        if working is source_image:
            working = source_image.copy()

        if max(working.width, working.height) > max_side:
            working.thumbnail((max_side, max_side), self._resample_mode(Image))

        if working.mode not in ['RGB', 'RGBA', 'L']:
            converted = working.convert('RGBA' if self._image_has_alpha(working) else 'RGB')
            working.close()
            working = converted
        return working

    def _image_to_data_url(self, image):
        preview_format = 'PNG'
        mime_type = 'image/png'
        image_to_save = image
        should_close = False
        if image.mode not in ['RGB', 'RGBA', 'L']:
            image_to_save = image.convert('RGBA' if self._image_has_alpha(image) else 'RGB')
            should_close = True

        buffer = BytesIO()
        try:
            image_to_save.save(buffer, format=preview_format, optimize=True)
            encoded = base64.b64encode(buffer.getvalue()).decode('ascii')
            return f'data:{mime_type};base64,{encoded}'
        finally:
            buffer.close()
            if should_close:
                image_to_save.close()

    def _build_preview_item(self, file_path, preview_image, source_image):
        return {
            'path': file_path,
            'name': os.path.basename(file_path),
            'preview_url': self._image_to_data_url(preview_image),
            'preview_width': int(preview_image.width),
            'preview_height': int(preview_image.height),
            'width': int(source_image.width),
            'height': int(source_image.height),
            'format': self._normalize_format_name(source_image.format or self._path_format(file_path)),
            'file_size': os.path.getsize(file_path),
            'aspect_ratio': self._format_ratio(source_image.width, source_image.height),
            'has_alpha': self._image_has_alpha(source_image)
        }

    def _image_has_alpha(self, image):
        if image.mode in ['RGBA', 'LA']:
            return True
        return 'transparency' in getattr(image, 'info', {})

    def _parse_hex_color(self, color_text):
        value = str(color_text or '#FFFFFF').strip().lstrip('#')
        if len(value) == 3:
            value = ''.join(char * 2 for char in value)
        if len(value) != 6 or not re.fullmatch(r'[0-9a-fA-F]{6}', value):
            raise ValueError('颜色值必须为 6 位十六进制，例如 #FFFFFF')
        return tuple(int(value[index:index + 2], 16) for index in range(0, 6, 2))

    def _sanitize_filename(self, value):
        cleaned = re.sub(r'[<>:"/\\|?*]+', '_', str(value or ''))
        cleaned = re.sub(r'\s+', ' ', cleaned).strip().rstrip('.')
        return cleaned[:180]

    def _resolve_output_path(self, file_path, exist_strategy):
        if not os.path.exists(file_path):
            return file_path
        if exist_strategy == 'overwrite':
            return file_path
        if exist_strategy == 'skip':
            return None

        directory = os.path.dirname(file_path)
        file_name = os.path.basename(file_path)
        stem, ext = os.path.splitext(file_name)
        counter = 1
        while True:
            candidate = os.path.join(directory, f'{stem}_{counter}{ext}')
            if not os.path.exists(candidate):
                return candidate
            counter += 1

    def _build_batch_result(self, action_name, output_dir, created_files, skipped_files, failed_files):
        created_count = len(created_files)
        skipped_count = len(skipped_files)
        failed_count = len(failed_files)
        if created_count == 0 and failed_count > 0:
            return {
                'success': False,
                'message': f'{action_name}失败，未成功生成任何文件',
                'output_dir': output_dir,
                'created_files': [],
                'skipped_files': skipped_files,
                'failed_files': failed_files
            }

        message = f'{action_name}完成，共生成 {created_count} 个文件'
        if skipped_count > 0:
            message += f'，跳过 {skipped_count} 个'
        if failed_count > 0:
            message += f'，失败 {failed_count} 个'

        return {
            'success': True,
            'message': message,
            'output_dir': output_dir,
            'created_count': created_count,
            'skipped_count': skipped_count,
            'failed_count': failed_count,
            'created_files': created_files,
            'skipped_files': skipped_files,
            'failed_files': failed_files
        }

    def _calculate_reduction_ratio(self, before_size, after_size):
        if before_size <= 0:
            return 0
        return round(max(before_size - after_size, 0) / before_size * 100, 2)

    def _format_ratio(self, width, height):
        if not width or not height:
            return '-'
        divisor = math.gcd(int(width), int(height)) or 1
        return f'{int(width / divisor)}:{int(height / divisor)}'
