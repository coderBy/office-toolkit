import os
import re
import sys
import traceback


def _get_app_root():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


class PdfImageConverter:
    def __init__(self):
        self._ensure_vendor_path()

    def convert_pdf_to_images(self, file_path, output_dir, options=None):
        options = options or {}

        try:
            if not file_path or not os.path.exists(file_path):
                return {'success': False, 'message': 'PDF 文件不存在'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            image_format = str(options.get('image_format', 'png') or 'png').lower()
            if image_format not in ['png', 'jpg', 'jpeg']:
                return {'success': False, 'message': f'不支持的图片格式: {image_format}'}
            if image_format == 'jpeg':
                image_format = 'jpg'

            try:
                dpi = int(options.get('dpi', 150) or 150)
            except (TypeError, ValueError):
                return {'success': False, 'message': 'DPI 必须为整数'}
            if dpi < 72 or dpi > 600:
                return {'success': False, 'message': 'DPI 需在 72 到 600 之间'}

            try:
                quality = int(options.get('quality', 90) or 90)
            except (TypeError, ValueError):
                return {'success': False, 'message': '图片质量必须为整数'}
            if quality < 30 or quality > 100:
                return {'success': False, 'message': '图片质量需在 30 到 100 之间'}

            color_mode = str(options.get('color_mode', 'color') or 'color').lower()
            if color_mode not in ['color', 'gray']:
                return {'success': False, 'message': '颜色模式仅支持 color 或 gray'}

            exist_strategy = str(options.get('exist_strategy', 'rename') or 'rename').lower()
            if exist_strategy not in ['overwrite', 'rename', 'skip']:
                return {'success': False, 'message': '同名文件策略仅支持 overwrite、rename、skip'}

            create_subfolder = bool(options.get('create_subfolder', True))
            page_range_text = str(options.get('page_range', '') or '').strip()
            password = str(options.get('password', '') or '')
            output_name_template = str(
                options.get('output_name_template', '{pdf_name}_page_{page_no}') or '{pdf_name}_page_{page_no}'
            ).strip()
            if '{page_no}' not in output_name_template:
                return {'success': False, 'message': '输出命名规则必须包含 {page_no}'}

            deps = self._require_pdfium()
            PdfDocument = deps['PdfDocument']

            pdf_name = os.path.splitext(os.path.basename(file_path))[0]
            target_dir = output_dir
            if create_subfolder:
                target_dir = os.path.join(output_dir, self._sanitize_filename(f'{pdf_name}_images'))
            os.makedirs(target_dir, exist_ok=True)

            document = None
            created_files = []
            skipped_pages = []
            failed_pages = []

            try:
                try:
                    document = PdfDocument(file_path, password=password or None, autoclose=True)
                except Exception as open_error:
                    return {'success': False, 'message': self._build_open_pdf_message(open_error, password)}

                total_pages = len(document)
                if total_pages <= 0:
                    return {'success': False, 'message': 'PDF 没有可转换的页面'}

                page_indices = self._parse_page_range(page_range_text, total_pages)
                if not page_indices:
                    return {'success': False, 'message': '未匹配到任何需要转换的页码'}

                page_no_width = len(str(total_pages))
                render_scale = dpi / 72.0

                for page_index in page_indices:
                    page_no = page_index + 1
                    base_file_name = output_name_template.format(
                        pdf_name=pdf_name,
                        page_no=str(page_no).zfill(page_no_width),
                        page_index=page_index
                    )
                    base_file_name = self._sanitize_filename(base_file_name) or f'{pdf_name}_{page_no}'
                    output_path = os.path.join(target_dir, f'{base_file_name}.{image_format}')
                    final_path = self._resolve_output_path(output_path, exist_strategy)

                    if final_path is None:
                        skipped_pages.append(page_no)
                        continue

                    page = None
                    bitmap = None
                    image = None
                    try:
                        page = document.get_page(page_index)
                        bitmap = page.render(scale=render_scale)
                        image = bitmap.to_pil()

                        if color_mode == 'gray':
                            image = image.convert('L')
                        elif image.mode not in ['RGB', 'RGBA']:
                            image = image.convert('RGB')

                        if image_format == 'jpg':
                            if image.mode == 'RGBA':
                                image = image.convert('RGB')
                            image.save(final_path, format='JPEG', quality=quality, optimize=True)
                        else:
                            image.save(final_path, format='PNG', optimize=True)

                        created_files.append(final_path)
                    except Exception as page_error:
                        failed_pages.append({
                            'page_no': page_no,
                            'reason': str(page_error)
                        })
                    finally:
                        if image is not None:
                            try:
                                image.close()
                            except Exception:
                                pass
                        if bitmap is not None:
                            try:
                                bitmap.close()
                            except Exception:
                                pass
                        if page is not None:
                            try:
                                page.close()
                            except Exception:
                                pass

                success_count = len(created_files)
                skipped_count = len(skipped_pages)
                failed_count = len(failed_pages)

                if success_count == 0 and failed_count > 0:
                    return {
                        'success': False,
                        'message': 'PDF 转图片失败，未成功生成任何图片',
                        'output_dir': target_dir,
                        'created_files': [],
                        'skipped_pages': skipped_pages,
                        'failed_pages': failed_pages
                    }

                message = f'转换完成，共生成 {success_count} 张图片'
                if skipped_count > 0:
                    message += f'，跳过 {skipped_count} 页'
                if failed_count > 0:
                    message += f'，失败 {failed_count} 页'

                return {
                    'success': True,
                    'message': message,
                    'output_dir': target_dir,
                    'created_count': success_count,
                    'skipped_count': skipped_count,
                    'failed_count': failed_count,
                    'created_files': created_files,
                    'skipped_pages': skipped_pages,
                    'failed_pages': failed_pages,
                    'page_range_resolved': [index + 1 for index in page_indices],
                    'format': image_format,
                    'dpi': dpi,
                    'color_mode': color_mode
                }
            finally:
                if document is not None:
                    try:
                        document.close()
                    except Exception:
                        pass
        except Exception as e:
            error_msg = traceback.format_exc()
            print(f'Convert PDF to images error:\n{error_msg}')
            return {'success': False, 'message': f'PDF 转图片失败: {str(e)}'}

    def _ensure_vendor_path(self):
        vendor_path = os.path.join(_get_app_root(), '.tmp_pdf_vendor')
        if os.path.isdir(vendor_path) and vendor_path not in sys.path:
            sys.path.insert(0, vendor_path)

    def _require_pdfium(self):
        self._ensure_vendor_path()
        try:
            import pypdfium2 as pdfium
            return {'PdfDocument': pdfium.PdfDocument}
        except ImportError as exc:
            raise RuntimeError('缺少 pypdfium2 依赖，请先安装 pypdfium2') from exc

    def _build_open_pdf_message(self, error, password):
        error_text = str(error).lower()
        if 'password' in error_text or 'security' in error_text or 'encrypted' in error_text:
            if password:
                return 'PDF 密码不正确，无法读取文件'
            return '该 PDF 已加密，请输入打开密码'
        return f'打开 PDF 失败: {str(error)}'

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
