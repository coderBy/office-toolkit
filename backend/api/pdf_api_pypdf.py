import io
import os
import re
import subprocess
import sys
import traceback

from .pdf_image_converter import PdfImageConverter

try:
    import webview
except ImportError:
    webview = None


def _get_app_root():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


class PdfApi:
    IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.webp'}
    PAPER_SIZES = {
        'a4': (595, 842),
        'letter': (612, 792)
    }
    POSITION_KEYS = {
        'top_left', 'top_center', 'top_right',
        'center_left', 'center', 'center_right',
        'bottom_left', 'bottom_center', 'bottom_right'
    }
    CJK_FONT_CANDIDATES = (
        'msyh.ttc',
        'msyhbd.ttc',
        'msyhl.ttc',
        'simsun.ttc',
        'simsunb.ttf',
        'simhei.ttf',
        'simkai.ttf',
        'Deng.ttf',
        'Dengb.ttf',
        'Dengl.ttf',
        'NotoSansSC-VF.ttf',
        'Noto Sans SC (TrueType).otf'
    )
    DEFAULT_PERMISSION_KEYS = [
        'print', 'copy', 'modify', 'annotate', 'form', 'assemble', 'print_hq', 'accessibility'
    ]

    def __init__(self):
        self._cached_reportlab_font_name = None
        self._image_converter = PdfImageConverter()
        self._ensure_vendor_path()

    def get_info(self):
        return 'PDF Tool API is ready'

    def _get_webview_window(self):
        if webview is None:
            raise RuntimeError('缺少 pywebview 依赖，请先安装 pywebview')
        if not getattr(webview, 'windows', None):
            raise RuntimeError('当前没有可用的桌面窗口实例')
        return webview.windows[0]

    def select_pdf_file(self):
        """选择单个 PDF 文件"""
        try:
            window = self._get_webview_window()
            file_types = ('PDF Files (*.pdf)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=file_types
            )
            if result:
                return result[0] if isinstance(result, (tuple, list)) else result
            return None
        except Exception as e:
            print(f'Error selecting PDF file: {e}')
            return None

    def select_pdf_or_image_files(self):
        """选择多个 PDF 或图片文件"""
        try:
            window = self._get_webview_window()
            file_types = (
                'PDF Files (*.pdf)',
                'Image Files (*.png;*.jpg;*.jpeg;*.bmp;*.webp)',
                'All files (*.*)'
            )
            result = window.create_file_dialog(
                webview.OPEN_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.OPEN,
                allow_multiple=True,
                file_types=file_types
            )
            return list(result) if result else []
        except Exception as e:
            print(f'Error selecting PDF/image files: {e}')
            return []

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

    def select_directory(self):
        """选择目录，供需要输入源目录的场景复用"""
        return self.select_output_directory()

    def select_save_pdf_path(self, default_name='处理结果.pdf'):
        """选择 PDF 保存路径"""
        try:
            window = self._get_webview_window()
            file_types = ('PDF Files (*.pdf)', 'All files (*.*)')
            result = window.create_file_dialog(
                webview.SAVE_DIALOG if not hasattr(webview, 'FileDialog') else webview.FileDialog.SAVE,
                save_filename=default_name,
                file_types=file_types
            )
            if result:
                selected = result[0] if isinstance(result, (tuple, list)) else result
                return self._ensure_pdf_extension(selected)
            return None
        except Exception as e:
            print(f'Error selecting PDF save path: {e}')
            return None

    def inspect_pdf(self, file_path, password=None):
        """读取 PDF 基础信息，用于转换前预检"""
        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']

            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}

            reader = PdfReader(file_path)
            auth_result = self._authenticate_reader(reader, password or '')
            if not auth_result['success']:
                return auth_result

            return {
                'success': True,
                'message': 'PDF 信息读取成功',
                'file_name': os.path.basename(file_path),
                'file_size': os.path.getsize(file_path),
                'page_count': len(reader.pages),
                'is_encrypted': bool(reader.is_encrypted),
                'metadata': self._extract_metadata(reader),
                'first_page_size': self._get_first_page_size_from_reader(reader)
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Inspect PDF error:\n{error_msg}')
            return {'success': False, 'message': f'读取 PDF 信息失败: {str(e)}'}

    def inspect_merge_sources(self, items):
        """检查待合成的 PDF 或图片源文件"""
        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            normalized_items = self._normalize_source_items(items)
            if not normalized_items:
                return {'success': False, 'message': '请先选择至少一个 PDF 或图片文件'}

            file_items = []
            total_output_pages = 0

            for item in normalized_items:
                path = item.get('path')
                if not path or not os.path.exists(path):
                    file_items.append({
                        'path': path,
                        'name': os.path.basename(path) if path else '',
                        'source_type': 'unknown',
                        'valid': False,
                        'message': '文件不存在'
                    })
                    continue

                source_type = self._detect_source_type(path)
                base = {
                    'path': path,
                    'name': os.path.basename(path),
                    'source_type': source_type,
                    'page_range': item.get('page_range', ''),
                    'password': item.get('password', ''),
                    'valid': True,
                    'message': '可用于合成'
                }

                if source_type == 'pdf':
                    reader = PdfReader(path)
                    auth_result = self._authenticate_reader(reader, item.get('password', ''))
                    if not auth_result['success']:
                        base['valid'] = False
                        base['message'] = auth_result['message']
                        base['page_count'] = None
                    else:
                        selected_pages = self._parse_page_range(item.get('page_range', ''), len(reader.pages))
                        base['page_count'] = len(reader.pages)
                        base['selected_page_count'] = len(selected_pages)
                        base['page_size'] = self._get_first_page_size_from_reader(reader)
                        total_output_pages += len(selected_pages)
                elif source_type == 'image':
                    width, height = self._get_image_dimensions(path)
                    base['page_count'] = 1
                    base['selected_page_count'] = 1
                    base['image_size'] = {'width_px': width, 'height_px': height}
                    total_output_pages += 1
                else:
                    base['valid'] = False
                    base['message'] = '仅支持 PDF 或图片文件'

                file_items.append(base)

            valid_items = [item for item in file_items if item.get('valid')]
            return {
                'success': True,
                'message': '源文件检查完成',
                'files': file_items,
                'summary': {
                    'total_files': len(file_items),
                    'valid_files': len(valid_items),
                    'invalid_files': len(file_items) - len(valid_items),
                    'estimated_output_pages': total_output_pages
                }
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Inspect merge sources error:\n{error_msg}')
            return {'success': False, 'message': f'检查源文件失败: {str(e)}'}

    def inspect_smart_merge(self, config=None):
        """预检查智能合并任务"""
        try:
            plan = self._build_smart_merge_plan(config or {})
            groups = []
            total_source_files = 0
            total_output_pages = 0
            valid_groups = 0

            for group in plan['groups']:
                if group.get('items'):
                    inspection = self.inspect_merge_sources(group['items'])
                else:
                    inspection = {
                        'success': True,
                        'files': [],
                        'summary': {
                            'total_files': 0,
                            'valid_files': 0,
                            'invalid_files': 0,
                            'estimated_output_pages': 0
                        }
                    }

                inspection_summary = inspection.get('summary', {})
                all_files_valid = inspection.get('success', False) and inspection_summary.get('invalid_files', 0) == 0
                group_valid = bool(group.get('valid', True)) and bool(group.get('items')) and all_files_valid
                if group_valid:
                    valid_groups += 1

                total_source_files += inspection_summary.get('total_files', 0)
                total_output_pages += inspection_summary.get('estimated_output_pages', 0)
                groups.append({
                    'group_name': group.get('group_name'),
                    'output_name': group.get('output_name'),
                    'keyword': group.get('keyword', ''),
                    'mode': plan['mode'],
                    'valid': group_valid,
                    'message': group.get('message') if group.get('message') and not group_valid else ('可执行' if group_valid else '存在异常，请先调整配置'),
                    'cover_file': group.get('cover_file'),
                    'matched_file_count': group.get('matched_file_count', 0),
                    'source_file_count': inspection_summary.get('total_files', len(group.get('items', []))),
                    'estimated_output_pages': inspection_summary.get('estimated_output_pages', 0),
                    'files': inspection.get('files', [])
                })

            total_groups = len(groups)
            return {
                'success': True,
                'message': f'预检查完成，共识别 {total_groups} 个待输出 PDF',
                'mode': plan['mode'],
                'mode_label': plan['mode_label'],
                'groups': groups,
                'summary': {
                    'total_groups': total_groups,
                    'valid_groups': valid_groups,
                    'invalid_groups': total_groups - valid_groups,
                    'total_source_files': total_source_files,
                    'estimated_output_pages': total_output_pages
                }
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Inspect smart merge error:\n{error_msg}')
            return {'success': False, 'message': f'智能合并预检查失败: {str(e)}'}

    def smart_merge_pdfs(self, config, output_dir, options=None):
        """按目录规则批量生成多个 PDF"""
        options = options or {}

        try:
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}
            os.makedirs(output_dir, exist_ok=True)

            plan = self._build_smart_merge_plan(config or {})
            created_files = []
            skipped_groups = []

            for index, group in enumerate(plan['groups'], start=1):
                if not group.get('valid', True):
                    skipped_groups.append({
                        'index': index,
                        'group_name': group.get('group_name', f'group_{index}'),
                        'reason': group.get('message', '分组不可执行')
                    })
                    continue

                items = group.get('items', [])
                if not items:
                    skipped_groups.append({
                        'index': index,
                        'group_name': group.get('group_name', f'group_{index}'),
                        'reason': '分组中没有可合并文件'
                    })
                    continue

                output_name = self._sanitize_filename(group.get('output_name') or group.get('group_name') or f'group_{index}')
                save_path = os.path.join(output_dir, f'{output_name}.pdf')
                merge_result = self.merge_to_pdf(items, save_path, options)
                if merge_result.get('success'):
                    created_files.append({
                        'index': index,
                        'group_name': group.get('group_name', output_name),
                        'output_name': output_name,
                        'keyword': group.get('keyword', ''),
                        'save_path': merge_result.get('save_path'),
                        'created_pages': merge_result.get('created_pages', 0),
                        'source_file_count': len(items),
                        'matched_file_count': group.get('matched_file_count', 0)
                    })
                else:
                    skipped_groups.append({
                        'index': index,
                        'group_name': group.get('group_name', output_name),
                        'reason': merge_result.get('message', '生成失败')
                    })

            if not created_files:
                return {'success': False, 'message': '没有成功生成任何 PDF，请先执行预检查并修正异常项', 'created_files': [], 'skipped_groups': skipped_groups}

            return {
                'success': True,
                'message': f'智能合并完成，共生成 {len(created_files)} 个 PDF',
                'mode': plan['mode'],
                'mode_label': plan['mode_label'],
                'output_dir': output_dir,
                'created_count': len(created_files),
                'created_files': created_files,
                'skipped_groups': skipped_groups
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Smart merge PDFs error:\n{error_msg}')
            return {'success': False, 'message': f'智能合并失败: {str(e)}'}

    def merge_to_pdf(self, items, save_path, options=None):
        """将多个 PDF 或图片合成为一个 PDF"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            normalized_items = self._normalize_source_items(items)
            if not normalized_items:
                return {'success': False, 'message': '请至少选择一个待合成文件'}

            save_path = self._ensure_pdf_extension(save_path)
            if not save_path:
                return {'success': False, 'message': '请先选择保存路径'}

            exist_strategy = str(options.get('exist_strategy', 'overwrite') or 'overwrite').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            page_size_mode = str(options.get('image_page_size', 'a4') or 'a4').lower()
            orientation = str(options.get('page_orientation', 'portrait') or 'portrait').lower()
            fit_mode = str(options.get('image_fit_mode', 'contain') or 'contain').lower()
            if fit_mode not in ['contain', 'fill', 'stretch']:
                return {'success': False, 'message': '图片适配模式仅支持 contain、fill、stretch'}

            try:
                image_margin = max(int(options.get('image_margin', 20) or 0), 0)
            except (TypeError, ValueError):
                return {'success': False, 'message': '图片边距必须为整数'}

            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            final_save_path = self._resolve_output_path(save_path, exist_strategy)
            if final_save_path is None:
                return {'success': False, 'message': '保存路径已存在且策略为跳过'}

            writer = PdfWriter()
            processed_sources = []
            skipped_sources = []
            first_pdf_page_size = None
            created_pages = 0
            live_refs = []

            for index, item in enumerate(normalized_items, start=1):
                path = item.get('path')
                source_type = self._detect_source_type(path)
                if not path or not os.path.exists(path):
                    skipped_sources.append({
                        'index': index,
                        'name': os.path.basename(path) if path else '',
                        'reason': '文件不存在'
                    })
                    continue

                if source_type == 'pdf':
                    reader = PdfReader(path)
                    auth_result = self._authenticate_reader(reader, item.get('password', ''))
                    if not auth_result['success']:
                        skipped_sources.append({
                            'index': index,
                            'name': os.path.basename(path),
                            'reason': auth_result['message']
                        })
                        continue

                    page_indices = self._parse_page_range(item.get('page_range', ''), len(reader.pages))
                    if not page_indices:
                        skipped_sources.append({
                            'index': index,
                            'name': os.path.basename(path),
                            'reason': '未匹配到任何可插入页面'
                        })
                        continue

                    if first_pdf_page_size is None and len(reader.pages) > 0:
                        first_pdf_page_size = self._get_first_page_size_from_reader(reader)

                    for page_index in page_indices:
                        writer.add_page(reader.pages[page_index])
                        created_pages += 1

                    live_refs.append(reader)
                    processed_sources.append({
                        'index': index,
                        'name': os.path.basename(path),
                        'source_type': 'pdf',
                        'output_pages': len(page_indices)
                    })
                elif source_type == 'image':
                    width, height = self._get_image_dimensions(path)
                    page_width, page_height = self._resolve_image_target_page_size(
                        page_size_mode=page_size_mode,
                        orientation=orientation,
                        image_width=width,
                        image_height=height,
                        first_pdf_page_size=first_pdf_page_size
                    )
                    pdf_bytes = self._create_image_pdf_bytes(
                        image_path=path,
                        page_width=page_width,
                        page_height=page_height,
                        image_margin=image_margin,
                        fit_mode=fit_mode,
                        background_color=background_color
                    )
                    temp_reader = PdfReader(io.BytesIO(pdf_bytes))
                    writer.add_page(temp_reader.pages[0])
                    live_refs.append((pdf_bytes, temp_reader))
                    created_pages += 1
                    processed_sources.append({
                        'index': index,
                        'name': os.path.basename(path),
                        'source_type': 'image',
                        'output_pages': 1
                    })
                else:
                    skipped_sources.append({
                        'index': index,
                        'name': os.path.basename(path),
                        'reason': '不支持的文件类型'
                    })

            if created_pages == 0:
                return {'success': False, 'message': '没有成功添加任何页面，请检查源文件配置'}

            with open(final_save_path, 'wb') as output_stream:
                writer.write(output_stream)

            return {
                'success': True,
                'message': f'合成完成，共输出 {created_pages} 页',
                'save_path': final_save_path,
                'created_pages': created_pages,
                'processed_sources': processed_sources,
                'skipped_sources': skipped_sources
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Merge to PDF error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 合成失败: {str(e)}'}

    def split_pdf(self, file_path, output_dir, options=None):
        """按规则拆分 PDF 为多个文件"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            split_mode = str(options.get('split_mode', 'fixed') or 'fixed').lower()
            password = str(options.get('password', '') or '')
            page_range_text = str(options.get('page_range', '') or '').strip()
            naming_template = str(options.get('naming_template', '{pdf_name}_{index}_{range_label}') or '').strip()
            create_subfolder = bool(options.get('create_subfolder', True))
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            reader = PdfReader(file_path)
            auth_result = self._authenticate_reader(reader, password)
            if not auth_result['success']:
                return auth_result

            total_pages = len(reader.pages)
            if total_pages <= 0:
                return {'success': False, 'message': 'PDF 没有可拆分页面'}

            selected_pages = self._parse_page_range(page_range_text, total_pages)
            if not selected_pages:
                return {'success': False, 'message': '未匹配到任何可拆分页面'}

            tasks = self._build_split_tasks(split_mode, options, selected_pages, total_pages)
            if not tasks:
                return {'success': False, 'message': '未生成任何拆分任务，请检查拆分配置'}

            pdf_name = os.path.splitext(os.path.basename(file_path))[0]
            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, self._sanitize_filename(f'{pdf_name}_split'))
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            skipped_tasks = []
            metadata = self._normalize_metadata_for_writer(reader.metadata)
            source_encrypted = bool(reader.is_encrypted)

            total_task_count = len(tasks)
            for index, task in enumerate(tasks, start=1):
                pages = task.get('pages', [])
                if not pages:
                    skipped_tasks.append({'index': index, 'label': task.get('label', ''), 'reason': '没有匹配页面'})
                    continue

                variables = {
                    'pdf_name': pdf_name,
                    'index': str(index).zfill(len(str(total_task_count))),
                    'range_label': task.get('label', f'part_{index}'),
                    'start_page': str(pages[0] + 1),
                    'end_page': str(pages[-1] + 1)
                }
                file_name = self._render_filename_template(naming_template, variables) or f'{pdf_name}_{index}'
                file_name = self._sanitize_filename(file_name)
                output_path = os.path.join(target_dir, f'{file_name}.pdf')
                final_path = self._resolve_output_path(output_path, exist_strategy)

                if final_path is None:
                    skipped_tasks.append({'index': index, 'label': task.get('label', ''), 'reason': '目标文件已存在，已跳过'})
                    continue

                writer = PdfWriter()
                for page_index in pages:
                    writer.add_page(reader.pages[page_index])
                if metadata:
                    writer.add_metadata(metadata)
                self._reencrypt_if_needed(writer, source_encrypted, password)

                with open(final_path, 'wb') as output_stream:
                    writer.write(output_stream)

                created_files.append({
                    'index': index,
                    'label': task.get('label', ''),
                    'page_count': len(pages),
                    'save_path': final_path
                })

            if not created_files:
                return {
                    'success': False,
                    'message': '未生成任何拆分文件，请检查配置或同名策略',
                    'output_dir': target_dir,
                    'created_files': [],
                    'skipped_tasks': skipped_tasks
                }

            return {
                'success': True,
                'message': f'拆分完成，共生成 {len(created_files)} 个 PDF 文件',
                'output_dir': target_dir,
                'created_count': len(created_files),
                'created_files': created_files,
                'skipped_tasks': skipped_tasks
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Split PDF error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 拆分失败: {str(e)}'}

    def add_watermark(self, file_path, save_path, options=None):
        """为 PDF 添加文字或图片水印"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}

            save_path = self._ensure_pdf_extension(save_path)
            if not save_path:
                return {'success': False, 'message': '请先选择保存路径'}

            watermark_type = str(options.get('watermark_type', 'text') or 'text').lower()
            mode = str(options.get('mode', 'single') or 'single').lower()
            position = str(options.get('position', 'center') or 'center').lower()
            if position not in self.POSITION_KEYS:
                position = 'center'
            exist_strategy = str(options.get('exist_strategy', 'overwrite') or 'overwrite').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            password = str(options.get('password', '') or '')
            margin = max(int(options.get('margin', 20) or 20), 0)
            scale_percent = max(int(options.get('scale_percent', 30) or 30), 5)
            rotation = self._normalize_watermark_rotation(options.get('rotation', 0))

            reader = PdfReader(file_path)
            auth_result = self._authenticate_reader(reader, password)
            if not auth_result['success']:
                return auth_result

            page_indices = self._parse_page_range(options.get('page_range', ''), len(reader.pages))
            if not page_indices:
                return {'success': False, 'message': '未匹配到任何需要添加水印的页码'}

            if watermark_type == 'text':
                text = str(options.get('text', '') or '').strip()
                if not text:
                    return {'success': False, 'message': '请输入文字水印内容'}
                self._ensure_reportlab_font_for_text(text)
            elif watermark_type == 'image':
                image_path = str(options.get('image_path', '') or '').strip()
                if not image_path or not os.path.exists(image_path):
                    return {'success': False, 'message': '请选择有效的图片水印文件'}
            else:
                return {'success': False, 'message': '仅支持 text 或 image 两种水印类型'}

            final_save_path = self._resolve_output_path(save_path, exist_strategy)
            if final_save_path is None:
                return {'success': False, 'message': '目标文件已存在，且策略为跳过'}

            writer = PdfWriter(clone_from=reader)
            live_refs = [reader]

            for page_index in page_indices:
                page = writer.pages[page_index]
                page_width, page_height = self._get_page_dimensions(page)
                overlay_bytes = self._create_watermark_pdf_bytes(
                    page_width=page_width,
                    page_height=page_height,
                    watermark_type=watermark_type,
                    mode=mode,
                    position=position,
                    margin=margin,
                    rotation=rotation,
                    scale_percent=scale_percent,
                    text=str(options.get('text', '') or ''),
                    font_size=max(int(options.get('font_size', 36) or 36), 8),
                    text_color=self._parse_hex_color(options.get('text_color', '#999999')),
                    image_path=str(options.get('image_path', '') or '').strip()
                )
                overlay_reader = PdfReader(io.BytesIO(overlay_bytes))
                page.merge_page(overlay_reader.pages[0], over=True)
                try:
                    page.compress_content_streams()
                except Exception:
                    pass
                live_refs.append((overlay_bytes, overlay_reader))

            metadata = self._normalize_metadata_for_writer(reader.metadata)
            if metadata:
                writer.add_metadata(metadata)
            self._reencrypt_if_needed(writer, bool(reader.is_encrypted), password)

            with open(final_save_path, 'wb') as output_stream:
                writer.write(output_stream)

            return {
                'success': True,
                'message': f'水印添加完成，已处理 {len(page_indices)} 页',
                'save_path': final_save_path,
                'processed_pages': [index + 1 for index in page_indices]
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Add watermark error:\n{error_msg}')
            return {'success': False, 'message': f'添加水印失败: {str(e)}'}

    def convert_pdf_to_images(self, file_path, output_dir, options=None):
        """将 PDF 页面转换为图片"""
        return self._image_converter.convert_pdf_to_images(file_path, output_dir, options)

    def compress_pdf(self, file_path, save_path, options=None):
        """压缩 PDF 文件体积"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}

            save_path = self._ensure_pdf_extension(save_path)
            if not save_path:
                return {'success': False, 'message': '请先选择保存路径'}

            password = str(options.get('password', '') or '')
            profile = str(options.get('profile', 'balanced') or 'balanced').lower()
            if profile not in ['lossless', 'balanced', 'strong']:
                return {'success': False, 'message': '压缩档位仅支持 lossless、balanced、strong'}

            linearize = bool(options.get('linearize', True))
            preserve_metadata = bool(options.get('preserve_metadata', True))
            subset_fonts = bool(options.get('subset_fonts', True))
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            final_save_path = self._resolve_output_path(save_path, exist_strategy)
            if final_save_path is None:
                return {'success': False, 'message': '目标文件已存在，且策略为跳过'}

            original_size = os.path.getsize(file_path)
            reader = PdfReader(file_path)
            auth_result = self._authenticate_reader(reader, password)
            if not auth_result['success']:
                return auth_result

            compression_level_map = {
                'lossless': 3,
                'balanced': 6,
                'strong': 9
            }
            writer = PdfWriter()
            for page in reader.pages:
                try:
                    page.compress_content_streams(level=compression_level_map[profile])
                except TypeError:
                    page.compress_content_streams()
                except Exception:
                    pass
                writer.add_page(page)

            try:
                writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
            except TypeError:
                writer.compress_identical_objects()
            except Exception:
                pass

            if preserve_metadata:
                metadata = self._normalize_metadata_for_writer(reader.metadata)
                if metadata:
                    writer.add_metadata(metadata)

            self._reencrypt_if_needed(writer, bool(reader.is_encrypted), password)

            with open(final_save_path, 'wb') as output_stream:
                writer.write(output_stream)

            compressed_size = os.path.getsize(final_save_path)
            saved_bytes = max(original_size - compressed_size, 0)
            reduced_percent = round((saved_bytes / original_size) * 100, 2) if original_size > 0 else 0

            message = f'压缩完成，输出文件大小 {self._format_size_text(compressed_size)}'
            if saved_bytes > 0:
                message += f'，节省 {self._format_size_text(saved_bytes)}'
            elif compressed_size > original_size:
                message += '，但当前 PDF 结构不适合进一步压缩，体积未下降'

            notes = []
            if linearize:
                notes.append('当前方案未执行线性化，仅进行内容流压缩和重复对象整理')
            if subset_fonts:
                notes.append('当前方案未重写字体子集，仅保留结构压缩能力')
            if notes:
                message += '。' + '；'.join(notes)

            return {
                'success': True,
                'message': message,
                'save_path': final_save_path,
                'profile': profile,
                'original_size': original_size,
                'compressed_size': compressed_size,
                'saved_bytes': saved_bytes,
                'reduced_percent': reduced_percent,
                'linearize': linearize,
                'preserve_metadata': preserve_metadata
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Compress PDF error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 压缩失败: {str(e)}'}

    def encrypt_pdf(self, file_path, save_path, options=None):
        """为 PDF 添加密码和权限控制"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}

            save_path = self._ensure_pdf_extension(save_path)
            if not save_path:
                return {'success': False, 'message': '请先选择保存路径'}

            open_password = str(options.get('open_password', '') or '')
            user_password = str(options.get('user_password', '') or '')
            owner_password = str(options.get('owner_password', '') or '')
            algorithm = str(options.get('algorithm', 'aes256') or 'aes256').lower()
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()

            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}
            if algorithm not in ['aes128', 'aes256']:
                return {'success': False, 'message': '加密级别仅支持 aes128 或 aes256'}
            if not user_password and not owner_password:
                return {'success': False, 'message': '请至少设置一个打开密码或权限密码'}

            final_save_path = self._resolve_output_path(save_path, exist_strategy)
            if final_save_path is None:
                return {'success': False, 'message': '目标文件已存在，且策略为跳过'}

            reader = PdfReader(file_path)
            auth_result = self._authenticate_reader(reader, open_password)
            if not auth_result['success']:
                return auth_result

            final_owner_password = owner_password or user_password
            final_user_password = user_password
            writer = PdfWriter()
            for page in reader.pages:
                writer.add_page(page)

            metadata = self._normalize_metadata_for_writer(reader.metadata)
            if metadata:
                writer.add_metadata(metadata)

            writer.encrypt(
                user_password=final_user_password,
                owner_password=final_owner_password,
                permissions_flag=self._build_pdf_permissions(options.get('permissions')),
                algorithm='AES-128' if algorithm == 'aes128' else 'AES-256'
            )

            with open(final_save_path, 'wb') as output_stream:
                writer.write(output_stream)

            return {
                'success': True,
                'message': 'PDF 加密完成',
                'save_path': final_save_path,
                'algorithm': algorithm,
                'permissions': self._normalize_permission_keys(options.get('permissions')),
                'has_open_password': bool(final_user_password),
                'has_owner_password': bool(final_owner_password)
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Encrypt PDF error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 加密失败: {str(e)}'}

    def decrypt_pdf(self, file_path, save_path, options=None):
        """移除 PDF 密码保护"""
        options = options or {}

        try:
            deps = self._require_pypdf()
            PdfReader = deps['PdfReader']
            PdfWriter = deps['PdfWriter']
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}

            save_path = self._ensure_pdf_extension(save_path)
            if not save_path:
                return {'success': False, 'message': '请先选择保存路径'}

            open_password = str(options.get('open_password', '') or '')
            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            final_save_path = self._resolve_output_path(save_path, exist_strategy)
            if final_save_path is None:
                return {'success': False, 'message': '目标文件已存在，且策略为跳过'}

            reader = PdfReader(file_path)
            was_encrypted = bool(reader.is_encrypted)
            auth_result = self._authenticate_reader(reader, open_password)
            if not auth_result['success']:
                return auth_result

            writer = PdfWriter()
            for page in reader.pages:
                writer.add_page(page)

            metadata = self._normalize_metadata_for_writer(reader.metadata)
            if metadata:
                writer.add_metadata(metadata)

            with open(final_save_path, 'wb') as output_stream:
                writer.write(output_stream)

            return {
                'success': True,
                'message': 'PDF 解密完成' if was_encrypted else '源文件未加密，已另存为无密码副本',
                'save_path': final_save_path,
                'was_encrypted': was_encrypted
            }
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Decrypt PDF error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 解密失败: {str(e)}'}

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

    def _ensure_vendor_path(self):
        vendor_path = os.path.join(_get_app_root(), '.tmp_pdf_vendor')
        if os.path.isdir(vendor_path) and vendor_path not in sys.path:
            sys.path.insert(0, vendor_path)

    def _require_pypdf(self):
        self._ensure_vendor_path()
        try:
            from pypdf import PdfReader, PdfWriter
            from pypdf.constants import UserAccessPermissions
            return {
                'PdfReader': PdfReader,
                'PdfWriter': PdfWriter,
                'UserAccessPermissions': UserAccessPermissions
            }
        except ImportError as exc:
            raise RuntimeError('缺少 pypdf 依赖，请先安装 pypdf[crypto]') from exc

    def _require_reportlab(self):
        self._ensure_vendor_path()
        try:
            from reportlab.lib.utils import ImageReader
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.pdfgen import canvas
            return {
                'ImageReader': ImageReader,
                'TTFont': TTFont,
                'canvas': canvas,
                'pdfmetrics': pdfmetrics
            }
        except ImportError as exc:
            raise RuntimeError('缺少 reportlab 依赖，请先安装 reportlab') from exc

    def _authenticate_reader(self, reader, password):
        if not reader.is_encrypted:
            return {'success': True}

        result = reader.decrypt(password or '')
        if result:
            return {'success': True}
        if not password:
            return {'success': False, 'message': '该 PDF 已加密，请输入打开密码'}
        return {'success': False, 'message': 'PDF 密码不正确，无法读取文件'}

    def _normalize_source_items(self, items):
        normalized = []
        if not items:
            return normalized

        for item in items:
            if isinstance(item, str):
                normalized.append({
                    'path': item,
                    'page_range': '',
                    'password': ''
                })
            elif isinstance(item, dict):
                normalized.append({
                    'path': item.get('path'),
                    'page_range': str(item.get('page_range', '') or ''),
                    'password': str(item.get('password', '') or '')
                })
        return normalized

    def _build_smart_merge_plan(self, config):
        mode = str((config or {}).get('mode', 'subfolders') or 'subfolders').strip().lower()
        if mode == 'subfolders':
            return self._build_subfolder_merge_plan(config or {})
        if mode == 'keyword_match':
            return self._build_keyword_match_merge_plan(config or {})
        raise ValueError('智能合并模式仅支持 subfolders 或 keyword_match')

    def _build_subfolder_merge_plan(self, config):
        root_dir = os.path.abspath(str(config.get('root_dir', '') or '').strip())
        if not root_dir:
            raise ValueError('请选择来源根目录')
        if not os.path.isdir(root_dir):
            raise ValueError('来源根目录不存在')

        recursive = self._to_bool(config.get('recursive', True), True)
        child_dirs = []
        for entry in os.scandir(root_dir):
            if entry.is_dir():
                child_dirs.append(entry.path)
        child_dirs.sort(key=self._natural_sort_key)

        if not child_dirs:
            raise ValueError('来源根目录下没有子目录，无法按子目录生成 PDF')

        groups = []
        for child_dir in child_dirs:
            files = self._collect_supported_files(child_dir, recursive=recursive)
            group_name = os.path.basename(child_dir)
            groups.append({
                'group_name': group_name,
                'output_name': group_name,
                'keyword': group_name,
                'cover_file': None,
                'matched_file_count': 0,
                'valid': bool(files),
                'message': '该子目录下没有可用的 PDF 或图片文件' if not files else '可执行',
                'items': [{'path': path, 'page_range': '', 'password': ''} for path in files]
            })

        return {
            'mode': 'subfolders',
            'mode_label': '按子目录生成 PDF',
            'groups': groups
        }

    def _build_keyword_match_merge_plan(self, config):
        cover_dir = os.path.abspath(str(config.get('cover_dir', '') or '').strip())
        match_dir = os.path.abspath(str(config.get('match_dir', '') or '').strip())
        if not cover_dir:
            raise ValueError('请选择首页来源目录')
        if not match_dir:
            raise ValueError('请选择匹配来源目录')
        if not os.path.isdir(cover_dir):
            raise ValueError('首页来源目录不存在')
        if not os.path.isdir(match_dir):
            raise ValueError('匹配来源目录不存在')

        cover_recursive = self._to_bool(config.get('cover_recursive', False), False)
        match_recursive = self._to_bool(config.get('match_recursive', True), True)
        match_type = str(config.get('match_type', 'contains') or 'contains').strip().lower()
        if match_type not in ['contains', 'exact', 'starts_with']:
            raise ValueError('匹配方式仅支持 contains、exact、starts_with')

        ignore_case = self._to_bool(config.get('ignore_case', True), True)
        include_cover_when_no_match = self._to_bool(config.get('include_cover_when_no_match', True), True)

        cover_files = self._collect_supported_files(cover_dir, recursive=cover_recursive)
        if not cover_files:
            raise ValueError('首页来源目录下没有可用的 PDF 或图片文件')

        match_files = self._collect_supported_files(match_dir, recursive=match_recursive)
        groups = []
        for cover_path in cover_files:
            keyword = os.path.splitext(os.path.basename(cover_path))[0].strip()
            normalized_keyword = self._normalize_match_text(keyword, ignore_case)
            matched_paths = []
            for candidate_path in match_files:
                if os.path.abspath(candidate_path) == os.path.abspath(cover_path):
                    continue

                candidate_name = os.path.splitext(os.path.basename(candidate_path))[0]
                normalized_candidate_name = self._normalize_match_text(candidate_name, ignore_case)
                if self._is_name_matched(normalized_keyword, normalized_candidate_name, match_type):
                    matched_paths.append(candidate_path)

            items = [{'path': cover_path, 'page_range': '', 'password': ''}]
            if matched_paths:
                items.extend({'path': path, 'page_range': '', 'password': ''} for path in matched_paths)

            group_valid = True
            group_message = '可执行'
            if not matched_paths and not include_cover_when_no_match:
                group_valid = False
                group_message = '未匹配到关联文件，且当前设置为无匹配时不生成 PDF'

            groups.append({
                'group_name': os.path.basename(cover_path),
                'output_name': os.path.splitext(os.path.basename(cover_path))[0],
                'keyword': keyword,
                'cover_file': cover_path,
                'matched_file_count': len(matched_paths),
                'valid': group_valid,
                'message': group_message,
                'items': items
            })

        return {
            'mode': 'keyword_match',
            'mode_label': '按首页文件关键字关联合并',
            'groups': groups
        }

    def _detect_source_type(self, path):
        ext = os.path.splitext(path or '')[1].lower()
        if ext == '.pdf':
            return 'pdf'
        if ext in self.IMAGE_EXTENSIONS:
            return 'image'
        return 'unknown'

    def _get_first_page_size_from_reader(self, reader):
        if len(reader.pages) <= 0:
            return None
        width, height = self._get_page_dimensions(reader.pages[0])
        return {
            'width_pt': round(width, 2),
            'height_pt': round(height, 2)
        }

    def _get_page_dimensions(self, page):
        return float(page.mediabox.width), float(page.mediabox.height)

    def _get_image_dimensions(self, path):
        deps = self._require_reportlab()
        image_reader = deps['ImageReader'](path)
        width, height = image_reader.getSize()
        return int(width), int(height)

    def _resolve_image_target_page_size(self, page_size_mode, orientation, image_width, image_height, first_pdf_page_size=None):
        if page_size_mode == 'original':
            width = float(image_width)
            height = float(image_height)
        elif page_size_mode == 'first_pdf' and first_pdf_page_size:
            width = float(first_pdf_page_size['width_pt'])
            height = float(first_pdf_page_size['height_pt'])
        else:
            width, height = self.PAPER_SIZES.get(page_size_mode, self.PAPER_SIZES['a4'])
            width = float(width)
            height = float(height)

        if orientation == 'landscape' and height > width:
            width, height = height, width
        elif orientation == 'portrait' and width > height:
            width, height = height, width
        elif orientation == 'auto' and page_size_mode == 'original':
            return width, height

        return width, height

    def _calculate_fit_rect(self, page_width, page_height, image_width, image_height, margin, fit_mode):
        content_width = max(float(page_width) - margin * 2, 1)
        content_height = max(float(page_height) - margin * 2, 1)

        if fit_mode == 'stretch':
            return margin, margin, content_width, content_height

        scale_x = content_width / max(float(image_width), 1.0)
        scale_y = content_height / max(float(image_height), 1.0)
        scale = min(scale_x, scale_y) if fit_mode == 'contain' else max(scale_x, scale_y)

        target_width = image_width * scale
        target_height = image_height * scale
        left = margin + (content_width - target_width) / 2
        bottom = margin + (content_height - target_height) / 2
        return left, bottom, target_width, target_height

    def _create_image_pdf_bytes(self, image_path, page_width, page_height, image_margin, fit_mode, background_color):
        deps = self._require_reportlab()
        buffer = io.BytesIO()
        pdf_canvas = deps['canvas'].Canvas(buffer, pagesize=(page_width, page_height))
        pdf_canvas.setFillColorRGB(*background_color)
        pdf_canvas.rect(0, 0, page_width, page_height, stroke=0, fill=1)

        image_reader = deps['ImageReader'](image_path)
        image_width, image_height = image_reader.getSize()
        left, bottom, draw_width, draw_height = self._calculate_fit_rect(
            page_width, page_height, image_width, image_height, image_margin, fit_mode
        )
        pdf_canvas.drawImage(image_reader, left, bottom, width=draw_width, height=draw_height, mask='auto')
        pdf_canvas.showPage()
        pdf_canvas.save()
        return buffer.getvalue()

    def _create_watermark_pdf_bytes(
        self,
        page_width,
        page_height,
        watermark_type,
        mode,
        position,
        margin,
        rotation,
        scale_percent,
        text,
        font_size,
        text_color,
        image_path
    ):
        deps = self._require_reportlab()
        buffer = io.BytesIO()
        pdf_canvas = deps['canvas'].Canvas(buffer, pagesize=(page_width, page_height))

        if watermark_type == 'text':
            font_name = self._resolve_reportlab_font_name(text)
            pdf_canvas.setFont(font_name, font_size)
            pdf_canvas.setFillColorRGB(*text_color)
            if mode == 'tiled':
                self._draw_tiled_text_watermark(pdf_canvas, text, font_name, font_size, page_width, page_height, margin, rotation)
            else:
                self._draw_single_text_watermark(
                    pdf_canvas, text, font_name, font_size, page_width, page_height, position, margin, rotation
                )
        else:
            image_reader = deps['ImageReader'](image_path)
            image_width, image_height = image_reader.getSize()
            if mode == 'tiled':
                self._draw_tiled_image_watermark(
                    pdf_canvas, image_reader, image_width, image_height, page_width, page_height, scale_percent, margin
                )
            else:
                self._draw_single_image_watermark(
                    pdf_canvas, image_reader, image_width, image_height, page_width, page_height, scale_percent, position, margin
                )

        pdf_canvas.showPage()
        pdf_canvas.save()
        return buffer.getvalue()

    def _draw_single_text_watermark(self, pdf_canvas, text, font_name, font_size, page_width, page_height, position, margin, rotation):
        deps = self._require_reportlab()
        text_width = max(deps['pdfmetrics'].stringWidth(text, font_name, font_size), font_size)
        text_height = max(font_size * 1.8, 24)
        left, bottom, box_width, box_height = self._resolve_position_rect(
            page_width, page_height, text_width, text_height, position, margin
        )
        center_x = left + box_width / 2
        center_y = bottom + box_height / 2

        pdf_canvas.saveState()
        pdf_canvas.translate(center_x, center_y)
        if rotation:
            pdf_canvas.rotate(rotation)
        pdf_canvas.drawCentredString(0, -font_size * 0.35, text)
        pdf_canvas.restoreState()

    def _draw_tiled_text_watermark(self, pdf_canvas, text, font_name, font_size, page_width, page_height, margin, rotation):
        deps = self._require_reportlab()
        text_width = max(deps['pdfmetrics'].stringWidth(text, font_name, font_size), font_size)
        step_x = max(text_width * 1.8, 180)
        step_y = max(font_size * 3.0, 100)
        start_y = margin + font_size

        while start_y < page_height - margin:
            start_x = margin
            while start_x < page_width - margin:
                pdf_canvas.saveState()
                pdf_canvas.translate(start_x, start_y)
                if rotation:
                    pdf_canvas.rotate(rotation)
                pdf_canvas.drawString(0, 0, text)
                pdf_canvas.restoreState()
                start_x += step_x
            start_y += step_y

    def _draw_single_image_watermark(self, pdf_canvas, image_reader, image_width, image_height, page_width, page_height, scale_percent, position, margin):
        target_width = page_width * (scale_percent / 100.0)
        ratio = target_width / max(float(image_width), 1.0)
        target_height = max(image_height * ratio, 1.0)
        left, bottom, _, _ = self._resolve_position_rect(
            page_width, page_height, target_width, target_height, position, margin
        )
        pdf_canvas.drawImage(image_reader, left, bottom, width=target_width, height=target_height, mask='auto')

    def _draw_tiled_image_watermark(self, pdf_canvas, image_reader, image_width, image_height, page_width, page_height, scale_percent, margin):
        target_width = max(page_width * (scale_percent / 100.0), 60)
        ratio = target_width / max(float(image_width), 1.0)
        target_height = max(image_height * ratio, 40)
        step_x = target_width + margin
        step_y = target_height + margin
        y = margin
        while y < page_height - margin:
            x = margin
            while x < page_width - margin:
                pdf_canvas.drawImage(image_reader, x, y, width=target_width, height=target_height, mask='auto')
                x += step_x
            y += step_y

    def _resolve_position_rect(self, page_width, page_height, box_width, box_height, position, margin):
        horizontal_map = {
            'left': margin,
            'center': (page_width - box_width) / 2,
            'right': page_width - margin - box_width
        }
        vertical_map = {
            'top': page_height - margin - box_height,
            'center': (page_height - box_height) / 2,
            'bottom': margin
        }

        vertical_key, horizontal_key = position.split('_', 1) if '_' in position else ('center', 'center')
        if position == 'center':
            vertical_key, horizontal_key = 'center', 'center'

        left = horizontal_map.get(horizontal_key, horizontal_map['center'])
        bottom = vertical_map.get(vertical_key, vertical_map['center'])
        return left, bottom, box_width, box_height

    def _normalize_watermark_rotation(self, rotation_value):
        try:
            rotation = float(rotation_value or 0)
        except (TypeError, ValueError):
            return 0

        rotation = rotation % 360
        if abs(rotation - 360) < 0.0001 or abs(rotation) < 0.0001:
            return 0
        return round(rotation, 2)

    def _is_basic_latin_text(self, text):
        for char in str(text or ''):
            if char.isspace():
                continue
            if ord(char) > 127:
                return False
        return True

    def _iter_cjk_font_paths(self):
        seen = set()
        font_dirs = []
        windir = os.environ.get('WINDIR')
        if windir:
            font_dirs.append(os.path.join(windir, 'Fonts'))
        font_dirs.extend([
            r'C:\Windows\Fonts',
            '/System/Library/Fonts',
            '/Library/Fonts',
            '/usr/share/fonts',
            '/usr/local/share/fonts'
        ])

        for font_dir in font_dirs:
            if not font_dir or not os.path.isdir(font_dir):
                continue
            for filename in self.CJK_FONT_CANDIDATES:
                font_path = os.path.join(font_dir, filename)
                if os.path.exists(font_path) and font_path not in seen:
                    seen.add(font_path)
                    yield font_path

    def _ensure_reportlab_font_for_text(self, text):
        if not self._is_basic_latin_text(text):
            self._resolve_reportlab_font_name(text)

    def _resolve_reportlab_font_name(self, text):
        deps = self._require_reportlab()
        pdfmetrics = deps['pdfmetrics']
        TTFont = deps['TTFont']

        if self._is_basic_latin_text(text):
            return 'Helvetica'

        if self._cached_reportlab_font_name:
            return self._cached_reportlab_font_name

        for index, font_path in enumerate(self._iter_cjk_font_paths(), start=1):
            font_name = f'WatermarkCJKFont{index}'
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                self._cached_reportlab_font_name = font_name
                return font_name
            except Exception:
                continue

        raise RuntimeError('未找到可用的中文字体，请安装微软雅黑、黑体或思源黑体等字体后重试')

    def _parse_page_range(self, page_range_text, total_pages):
        if not page_range_text:
            return list(range(total_pages))

        page_set = set()
        segments = [item.strip() for item in str(page_range_text).split(',') if item.strip()]
        if not segments:
            return list(range(total_pages))

        for segment in segments:
            if '-' in segment:
                start_text, end_text = [item.strip() for item in segment.split('-', 1)]
                if not start_text.isdigit() or not end_text.isdigit():
                    raise ValueError(f'无效的页码范围: {segment}')
                start = int(start_text)
                end = int(end_text)
                if start < 1 or end < 1 or start > total_pages or end > total_pages:
                    raise ValueError(f'页码超出范围: {segment}，总页数为 {total_pages}')
                if start > end:
                    raise ValueError(f'起始页不能大于结束页: {segment}')
                for page_no in range(start, end + 1):
                    page_set.add(page_no - 1)
            else:
                if not segment.isdigit():
                    raise ValueError(f'无效的页码: {segment}')
                page_no = int(segment)
                if page_no < 1 or page_no > total_pages:
                    raise ValueError(f'页码超出范围: {segment}，总页数为 {total_pages}')
                page_set.add(page_no - 1)

        return sorted(page_set)

    def _parse_hex_color(self, color_value):
        raw = str(color_value or '#999999').strip()
        if not raw.startswith('#'):
            raw = f'#{raw}'
        if not re.match(r'^#[0-9A-Fa-f]{6}$', raw):
            raise ValueError('颜色值必须为 6 位十六进制格式，如 #999999')

        return (
            int(raw[1:3], 16) / 255.0,
            int(raw[3:5], 16) / 255.0,
            int(raw[5:7], 16) / 255.0
        )

    def _render_filename_template(self, template, variables):
        value = str(template or '')
        for key, item in variables.items():
            value = value.replace(f'{{{key}}}', str(item))
        return value

    def _sanitize_filename(self, value):
        cleaned = re.sub(r'[<>:"/\\|?*]+', '_', str(value or ''))
        cleaned = re.sub(r'\s+', ' ', cleaned).strip().rstrip('.')
        return cleaned[:180]

    def _collect_supported_files(self, directory, recursive=False):
        if not directory or not os.path.isdir(directory):
            return []

        results = []
        if recursive:
            for root, _, filenames in os.walk(directory):
                filenames.sort(key=self._natural_sort_key)
                for filename in filenames:
                    path = os.path.join(root, filename)
                    if self._detect_source_type(path) != 'unknown':
                        results.append(path)
        else:
            for entry in os.scandir(directory):
                if entry.is_file() and self._detect_source_type(entry.path) != 'unknown':
                    results.append(entry.path)

        results.sort(key=self._natural_sort_key)
        return results

    def _natural_sort_key(self, value):
        text = str(value or '')
        basename = os.path.basename(text).lower()
        return [int(part) if part.isdigit() else part for part in re.split(r'(\d+)', basename)]

    def _to_bool(self, value, default=False):
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        text = str(value).strip().lower()
        if text in ['1', 'true', 'yes', 'on']:
            return True
        if text in ['0', 'false', 'no', 'off']:
            return False
        return default

    def _normalize_match_text(self, value, ignore_case):
        text = str(value or '').strip()
        return text.lower() if ignore_case else text

    def _is_name_matched(self, keyword, candidate_name, match_type):
        if not keyword:
            return False
        if match_type == 'exact':
            return candidate_name == keyword
        if match_type == 'starts_with':
            return candidate_name.startswith(keyword)
        return keyword in candidate_name

    def _ensure_pdf_extension(self, path):
        if not path:
            return path
        return path if str(path).lower().endswith('.pdf') else f'{path}.pdf'

    def _normalize_permission_keys(self, permissions):
        if permissions is None:
            return list(self.DEFAULT_PERMISSION_KEYS)
        if isinstance(permissions, str):
            return [item.strip().lower() for item in permissions.split(',') if item.strip()]
        if isinstance(permissions, (list, tuple, set)):
            return [str(item).strip().lower() for item in permissions if str(item).strip()]
        return []

    def _build_pdf_permissions(self, permissions):
        deps = self._require_pypdf()
        UserAccessPermissions = deps['UserAccessPermissions']
        permission_map = {
            'print': UserAccessPermissions.PRINT,
            'copy': UserAccessPermissions.EXTRACT,
            'modify': UserAccessPermissions.MODIFY,
            'annotate': UserAccessPermissions.ADD_OR_MODIFY,
            'form': UserAccessPermissions.FILL_FORM_FIELDS,
            'assemble': UserAccessPermissions.ASSEMBLE_DOC,
            'print_hq': UserAccessPermissions.PRINT_TO_REPRESENTATION,
            'accessibility': UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS
        }

        permission_keys = self._normalize_permission_keys(permissions)
        permission_value = UserAccessPermissions(0)
        for key in permission_keys:
            permission_value |= permission_map.get(key, UserAccessPermissions(0))
        return permission_value

    def _extract_metadata(self, reader):
        metadata = reader.metadata or {}
        return {
            'title': self._metadata_value(metadata, 'title', '/Title'),
            'author': self._metadata_value(metadata, 'author', '/Author'),
            'subject': self._metadata_value(metadata, 'subject', '/Subject'),
            'keywords': self._metadata_value(metadata, 'keywords', '/Keywords'),
            'creator': self._metadata_value(metadata, 'creator', '/Creator'),
            'producer': self._metadata_value(metadata, 'producer', '/Producer')
        }

    def _metadata_value(self, metadata, attr_name, key_name):
        value = getattr(metadata, attr_name, None)
        if value is None and hasattr(metadata, 'get'):
            value = metadata.get(key_name)
        return str(value or '')

    def _normalize_metadata_for_writer(self, metadata):
        if not metadata:
            return {}

        mapping = {
            '/Title': self._metadata_value(metadata, 'title', '/Title'),
            '/Author': self._metadata_value(metadata, 'author', '/Author'),
            '/Subject': self._metadata_value(metadata, 'subject', '/Subject'),
            '/Keywords': self._metadata_value(metadata, 'keywords', '/Keywords'),
            '/Creator': self._metadata_value(metadata, 'creator', '/Creator'),
            '/Producer': self._metadata_value(metadata, 'producer', '/Producer')
        }
        return {key: value for key, value in mapping.items() if value}

    def _build_split_tasks(self, split_mode, options, selected_pages, total_pages):
        if split_mode == 'fixed':
            try:
                chunk_size = int(options.get('chunk_size', 1) or 1)
            except (TypeError, ValueError):
                raise ValueError('每份页数必须为整数')
            if chunk_size < 1:
                raise ValueError('每份页数必须大于等于 1')

            tasks = []
            for index in range(0, len(selected_pages), chunk_size):
                pages = selected_pages[index:index + chunk_size]
                label = f'page_{pages[0] + 1}_to_{pages[-1] + 1}'
                tasks.append({'label': label, 'pages': pages})
            return tasks

        if split_mode == 'single':
            return [{'label': f'page_{page + 1}', 'pages': [page]} for page in selected_pages]

        if split_mode == 'odd_even':
            odd_pages = [page for page in selected_pages if (page + 1) % 2 == 1]
            even_pages = [page for page in selected_pages if (page + 1) % 2 == 0]
            tasks = []
            if odd_pages:
                tasks.append({'label': 'odd_pages', 'pages': odd_pages})
            if even_pages:
                tasks.append({'label': 'even_pages', 'pages': even_pages})
            return tasks

        if split_mode == 'ranges':
            ranges_text = str(options.get('ranges_text', '') or '').strip()
            return self._parse_named_ranges(ranges_text, total_pages)

        raise ValueError(f'不支持的拆分模式: {split_mode}')

    def _parse_named_ranges(self, ranges_text, total_pages):
        rows = [item.strip() for item in ranges_text.splitlines() if item.strip()]
        if not rows:
            raise ValueError('请至少输入一条自定义页码范围')

        tasks = []
        for index, row in enumerate(rows, start=1):
            if '=' in row:
                label_text, range_text = row.split('=', 1)
                label = label_text.strip() or f'range_{index}'
                page_range = range_text.strip()
            else:
                label = f'range_{index}'
                page_range = row

            pages = self._parse_page_range(page_range, total_pages)
            if pages:
                tasks.append({
                    'label': self._sanitize_filename(label),
                    'pages': pages
                })
        return tasks

    def _format_size_text(self, size):
        value = float(size or 0)
        if value < 1024:
            return f'{int(value)} B'
        if value < 1024 * 1024:
            return f'{value / 1024:.1f} KB'
        if value < 1024 * 1024 * 1024:
            return f'{value / 1024 / 1024:.1f} MB'
        return f'{value / 1024 / 1024 / 1024:.2f} GB'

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

    def _reencrypt_if_needed(self, writer, source_encrypted, password):
        if source_encrypted and password:
            writer.encrypt(user_password=password, owner_password=password, algorithm='AES-256')
