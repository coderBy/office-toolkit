import json
import math
import os
import traceback


class ImageApiExtraMixin:
    ID_PHOTO_PRESETS = {
        'one_inch': {'label': '一寸', 'width': 295, 'height': 413},
        'small_one_inch': {'label': '小一寸', 'width': 260, 'height': 378},
        'two_inch': {'label': '二寸', 'width': 413, 'height': 579},
        'social': {'label': '社保', 'width': 358, 'height': 441},
        'exam': {'label': '考试报名', 'width': 413, 'height': 531}
    }

    def inspect_image_metadata(self, file_paths):
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}

            items = []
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
                        exif_map = self._extract_exif_map_extra(image)
                        items.append({
                            'path': path,
                            'name': os.path.basename(path),
                            'valid': True,
                            'format': self._normalize_format_name(image.format or self._path_format(path)),
                            'width': int(image.width),
                            'height': int(image.height),
                            'mode': image.mode,
                            'has_exif': bool(exif_map),
                            'metadata_count': len(exif_map),
                            'icc_profile': bool(image.info.get('icc_profile')),
                            'metadata_preview': exif_map
                        })
                except Exception as image_error:
                    items.append({
                        'path': path,
                        'name': os.path.basename(path),
                        'valid': False,
                        'message': f'元数据读取失败: {str(image_error)}'
                    })

            valid_count = len([item for item in items if item.get('valid')])
            exif_count = len([item for item in items if item.get('has_exif')])
            return {
                'success': True,
                'message': '元数据读取完成',
                'items': items,
                'summary': {
                    'total_files': len(items),
                    'valid_files': valid_count,
                    'files_with_exif': exif_count
                }
            }
        except Exception as e:
            print(f'Inspect metadata error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'读取图片元数据失败: {str(e)}'}

    def watermark_images(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            watermark_mode = str(options.get('watermark_mode', 'text') or 'text').lower()
            if watermark_mode not in ['text', 'image']:
                return {'success': False, 'message': '水印模式仅支持 text 或 image'}

            text = str(options.get('watermark_text', '仅供演示') or '仅供演示').strip()
            image_watermark_path = str(options.get('watermark_image_path', '') or '').strip()
            opacity = self._safe_int_extra(options.get('opacity', 35), '透明度必须为整数')
            font_size = self._safe_int_extra(options.get('font_size', 36), '字号必须为整数')
            margin = self._safe_int_extra(options.get('margin', 24), '边距必须为整数')
            scale_percent = self._safe_int_extra(options.get('scale_percent', 20), '水印缩放比例必须为整数')
            rotation = self._safe_int_extra(options.get('rotation', -25), '旋转角度必须为整数')
            color = self._parse_hex_color(options.get('color', '#FFFFFF'))
            position = str(options.get('position', 'bottom_right') or 'bottom_right').lower()
            custom_x_ratio = self._safe_float_extra(options.get('custom_x_ratio'), '自定义水印横向位置必须为数字')
            custom_y_ratio = self._safe_float_extra(options.get('custom_y_ratio'), '自定义水印纵向位置必须为数字')
            repeat = bool(options.get('repeat', False))
            output_format = self._normalize_target_format(options.get('output_format', 'same'))
            quality = self._normalize_quality(options.get('quality', 90), 90)
            create_subfolder = bool(options.get('create_subfolder', True))
            keep_metadata = bool(options.get('keep_metadata', True))
            exist_strategy = self._normalize_exist_strategy_extra(options.get('exist_strategy', 'rename'))
            output_name_template = str(options.get('output_name_template', '{image_name}_watermark') or '{image_name}_watermark').strip()
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))

            if watermark_mode == 'text' and not text:
                return {'success': False, 'message': '请输入文字水印内容'}
            if watermark_mode == 'image' and (not image_watermark_path or not os.path.exists(image_watermark_path)):
                return {'success': False, 'message': '请选择有效的 Logo 水印图片'}

            target_dir = os.path.join(output_dir, 'image_watermark') if create_subfolder else output_dir
            os.makedirs(target_dir, exist_ok=True)

            watermark_image = None
            if watermark_mode == 'image':
                watermark_image = Image.open(image_watermark_path).convert('RGBA')

            created_files = []
            failed_files = []
            skipped_files = []
            try:
                for path in normalized_paths:
                    if not os.path.exists(path):
                        failed_files.append({'name': os.path.basename(path), 'reason': '文件不存在'})
                        continue

                    image_name = os.path.splitext(os.path.basename(path))[0]
                    try:
                        with Image.open(path) as source_image:
                            working = ImageOps.exif_transpose(source_image)
                            marked = self._apply_watermark_extra(
                                working,
                                watermark_mode=watermark_mode,
                                text=text,
                                watermark_image=watermark_image,
                                opacity=opacity,
                                font_size=font_size,
                                color=color,
                                margin=margin,
                                position=position,
                                custom_x_ratio=custom_x_ratio,
                                custom_y_ratio=custom_y_ratio,
                                repeat=repeat,
                                rotation=rotation,
                                scale_percent=scale_percent
                            )
                            try:
                                source_format = self._normalize_target_format(source_image.format or self._path_format(path))
                                resolved_format = self._resolve_output_format(output_format, source_format)
                                base_name = output_name_template.format(image_name=image_name, mode=watermark_mode, position=position)
                                file_name = self._sanitize_filename(base_name) or f'{image_name}_watermark'
                                output_path = os.path.join(target_dir, f'{file_name}.{self._format_to_extension(resolved_format)}')
                                final_path = self._resolve_output_path(output_path, exist_strategy)
                                if final_path is None:
                                    skipped_files.append({'name': os.path.basename(path), 'reason': '同名文件已跳过'})
                                    continue

                                self._save_image(
                                    marked,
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
                                    'mode': watermark_mode,
                                    'position': position,
                                    'width': marked.width,
                                    'height': marked.height
                                })
                            finally:
                                marked.close()
                    except Exception as image_error:
                        failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})
            finally:
                if watermark_image is not None:
                    watermark_image.close()

            return self._build_batch_result('图片水印', target_dir, created_files, skipped_files, failed_files)
        except Exception as e:
            print(f'Watermark images error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'图片水印失败: {str(e)}'}

    def crop_images(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            crop_mode = str(options.get('crop_mode', 'ratio') or 'ratio').lower()
            if crop_mode not in ['ratio', 'margin', 'size']:
                return {'success': False, 'message': '裁剪模式仅支持 ratio、margin、size'}

            anchor = str(options.get('anchor', 'center') or 'center').lower()
            ratio_text = str(options.get('aspect_ratio', '1:1') or '1:1').strip()
            crop_width = self._safe_int_extra(options.get('crop_width', 0), '裁剪宽度必须为整数')
            crop_height = self._safe_int_extra(options.get('crop_height', 0), '裁剪高度必须为整数')
            custom_crop_width = self._safe_int_extra(options.get('custom_crop_width', 0), '自定义裁剪宽度必须为整数')
            custom_crop_height = self._safe_int_extra(options.get('custom_crop_height', 0), '自定义裁剪高度必须为整数')
            margin_left = self._safe_int_extra(options.get('margin_left', 0), '左边距必须为整数')
            margin_top = self._safe_int_extra(options.get('margin_top', 0), '上边距必须为整数')
            margin_right = self._safe_int_extra(options.get('margin_right', 0), '右边距必须为整数')
            margin_bottom = self._safe_int_extra(options.get('margin_bottom', 0), '下边距必须为整数')
            custom_left_ratio = self._safe_float_extra(options.get('custom_left_ratio'), '自定义裁剪横向位置必须为数字')
            custom_top_ratio = self._safe_float_extra(options.get('custom_top_ratio'), '自定义裁剪纵向位置必须为数字')
            resize_after_crop = bool(options.get('resize_after_crop', False))
            target_width = self._safe_int_extra(options.get('target_width', 0), '目标宽度必须为整数')
            target_height = self._safe_int_extra(options.get('target_height', 0), '目标高度必须为整数')
            output_format = self._normalize_target_format(options.get('output_format', 'same'))
            quality = self._normalize_quality(options.get('quality', 90), 90)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            create_subfolder = bool(options.get('create_subfolder', True))
            keep_metadata = bool(options.get('keep_metadata', True))
            exist_strategy = self._normalize_exist_strategy_extra(options.get('exist_strategy', 'rename'))
            output_name_template = str(options.get('output_name_template', '{image_name}_crop') or '{image_name}_crop').strip()

            if crop_mode == 'size' and (crop_width <= 0 or crop_height <= 0):
                return {'success': False, 'message': '固定尺寸裁剪时，裁剪宽高必须大于 0'}
            if resize_after_crop and (target_width <= 0 or target_height <= 0):
                return {'success': False, 'message': '启用裁后缩放时，目标宽高必须大于 0'}

            target_dir = os.path.join(output_dir, 'image_crop') if create_subfolder else output_dir
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []

            for path in normalized_paths:
                if not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path), 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        crop_box = self._build_crop_box_extra(
                            working.width,
                            working.height,
                            crop_mode,
                            anchor,
                            ratio_text,
                            crop_width,
                            crop_height,
                            custom_crop_width,
                            custom_crop_height,
                            margin_left,
                            margin_top,
                            margin_right,
                            margin_bottom,
                            custom_left_ratio,
                            custom_top_ratio
                        )
                        cropped = working.crop(crop_box)
                        try:
                            final_image = cropped
                            resized_after_crop = None
                            if resize_after_crop:
                                resized_after_crop = self._resize_image(
                                    cropped,
                                    target_width=target_width,
                                    target_height=target_height,
                                    resize_mode='cover',
                                    allow_enlarge=True,
                                    background_color=background_color,
                                    Image=Image,
                                    ImageOps=ImageOps
                                )
                                final_image = resized_after_crop

                            source_format = self._normalize_target_format(source_image.format or self._path_format(path))
                            resolved_format = self._resolve_output_format(output_format, source_format)
                            base_name = output_name_template.format(
                                image_name=image_name,
                                width=final_image.width,
                                height=final_image.height,
                                mode=crop_mode
                            )
                            file_name = self._sanitize_filename(base_name) or f'{image_name}_crop'
                            output_path = os.path.join(target_dir, f'{file_name}.{self._format_to_extension(resolved_format)}')
                            final_path = self._resolve_output_path(output_path, exist_strategy)
                            if final_path is None:
                                skipped_files.append({'name': os.path.basename(path), 'reason': '同名文件已跳过'})
                                if resized_after_crop is not None:
                                    resized_after_crop.close()
                                continue

                            self._save_image(
                                final_image,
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
                                'width': final_image.width,
                                'height': final_image.height,
                                'crop_box': {
                                    'left': crop_box[0],
                                    'top': crop_box[1],
                                    'right': crop_box[2],
                                    'bottom': crop_box[3]
                                }
                            })
                            if resized_after_crop is not None:
                                resized_after_crop.close()
                        finally:
                            cropped.close()
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            return self._build_batch_result('图片裁剪', target_dir, created_files, skipped_files, failed_files)
        except Exception as e:
            print(f'Crop images error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'图片裁剪失败: {str(e)}'}

    def create_collage(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if len(normalized_paths) < 2:
                return {'success': False, 'message': '拼图至少需要选择 2 张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            layout_mode = str(options.get('layout_mode', 'grid') or 'grid').lower()
            if layout_mode not in ['grid', 'horizontal', 'vertical']:
                return {'success': False, 'message': '拼图布局仅支持 grid、horizontal、vertical'}

            columns = self._safe_int_extra(options.get('columns', 3), '列数必须为整数')
            cell_width = self._safe_int_extra(options.get('cell_width', 600), '单元格宽度必须为整数')
            cell_height = self._safe_int_extra(options.get('cell_height', 600), '单元格高度必须为整数')
            gap = self._safe_int_extra(options.get('gap', 16), '间距必须为整数')
            padding = self._safe_int_extra(options.get('padding', 24), '边距必须为整数')
            output_format = self._normalize_target_format(options.get('output_format', 'jpg'), allow_same=False)
            quality = self._normalize_quality(options.get('quality', 92), 92)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            fill_mode = str(options.get('fill_mode', 'contain') or 'contain').lower()
            output_name = self._sanitize_filename(options.get('output_name', 'image_collage')) or 'image_collage'

            valid_paths = [path for path in normalized_paths if os.path.exists(path)]
            if len(valid_paths) < 2:
                return {'success': False, 'message': '有效图片数量不足，无法拼图'}

            count = len(valid_paths)
            if layout_mode == 'horizontal':
                rows = 1
                columns = count
            elif layout_mode == 'vertical':
                rows = count
                columns = 1
            else:
                rows = math.ceil(count / max(columns, 1))

            canvas_width = padding * 2 + columns * cell_width + max(columns - 1, 0) * gap
            canvas_height = padding * 2 + rows * cell_height + max(rows - 1, 0) * gap
            canvas = Image.new('RGB', (canvas_width, canvas_height), background_color)

            layout_items = []
            opened_images = []
            output_path = os.path.join(output_dir, f'{output_name}.{self._format_to_extension(output_format)}')
            try:
                for index, path in enumerate(valid_paths):
                    source_image = Image.open(path)
                    opened_images.append(source_image)
                    working = ImageOps.exif_transpose(source_image)
                    tile = self._resize_image(
                        working,
                        target_width=cell_width,
                        target_height=cell_height,
                        resize_mode='cover' if fill_mode == 'cover' else 'contain',
                        allow_enlarge=True,
                        background_color=background_color,
                        Image=Image,
                        ImageOps=ImageOps
                    )
                    try:
                        row = index // columns
                        col = index % columns
                        x = padding + col * (cell_width + gap)
                        y = padding + row * (cell_height + gap)
                        canvas.paste(tile, (x, y))
                        layout_items.append({
                            'index': index + 1,
                            'name': os.path.basename(path),
                            'x': x,
                            'y': y,
                            'width': tile.width,
                            'height': tile.height
                        })
                    finally:
                        tile.close()

                os.makedirs(output_dir, exist_ok=True)
                self._save_image(
                    canvas,
                    output_path,
                    output_format,
                    quality=quality,
                    background_color=background_color,
                    keep_metadata=False,
                    source_info={}
                )
            finally:
                canvas.close()
                for source_image in opened_images:
                    source_image.close()

            return {
                'success': True,
                'message': f'拼图完成，共合成 {count} 张图片',
                'output_dir': output_dir,
                'created_count': 1,
                'created_files': [{
                    'name': os.path.basename(output_path),
                    'save_path': output_path,
                    'width': canvas_width,
                    'height': canvas_height
                }],
                'layout_items': layout_items
            }
        except Exception as e:
            print(f'Create collage error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'拼图失败: {str(e)}'}

    def create_id_photos(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张人像图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            preset_key = str(options.get('preset_key', 'one_inch') or 'one_inch').lower()
            preset = self.ID_PHOTO_PRESETS.get(preset_key, self.ID_PHOTO_PRESETS['one_inch'])
            target_width = self._safe_int_extra(options.get('target_width', preset['width']), '证件照宽度必须为整数')
            target_height = self._safe_int_extra(options.get('target_height', preset['height']), '证件照高度必须为整数')
            background_color = self._parse_hex_color(options.get('background_color', '#1E90FF'))
            sheet_background = self._parse_hex_color(options.get('sheet_background_color', '#FFFFFF'))
            remove_background = bool(options.get('remove_background', True))
            tolerance = self._safe_int_extra(options.get('tolerance', 36), '容差必须为整数')
            feather = self._safe_int_extra(options.get('feather', 20), '羽化必须为整数')
            generate_layout = bool(options.get('generate_layout', True))
            copies_per_sheet = self._safe_int_extra(options.get('copies_per_sheet', 8), '排版数量必须为整数')
            output_format = self._normalize_target_format(options.get('output_format', 'jpg'), allow_same=False)
            quality = self._normalize_quality(options.get('quality', 95), 95)
            exist_strategy = self._normalize_exist_strategy_extra(options.get('exist_strategy', 'rename'))
            target_dir = os.path.join(output_dir, 'id_photo') if bool(options.get('create_subfolder', True)) else output_dir
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []

            for path in normalized_paths:
                if not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path), 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        portrait = working.convert('RGBA')
                        processed = portrait
                        if remove_background:
                            processed = self._remove_plain_background_extra(portrait, tolerance, feather)

                        photo_canvas = self._build_id_photo_canvas_extra(
                            processed,
                            target_width,
                            target_height,
                            background_color,
                            Image
                        )
                        try:
                            photo_output_path = os.path.join(
                                target_dir,
                                f'{self._sanitize_filename(image_name)}_{preset_key}.{self._format_to_extension(output_format)}'
                            )
                            photo_final_path = self._resolve_output_path(photo_output_path, exist_strategy)
                            if photo_final_path is None:
                                skipped_files.append({'name': os.path.basename(path), 'reason': '同名文件已跳过'})
                                continue

                            self._save_image(
                                photo_canvas,
                                photo_final_path,
                                output_format,
                                quality=quality,
                                background_color=background_color,
                                keep_metadata=False,
                                source_info={}
                            )
                            created_files.append({
                                'name': os.path.basename(path),
                                'save_path': photo_final_path,
                                'width': target_width,
                                'height': target_height,
                                'preset': preset['label'],
                                'type': 'photo'
                            })

                            if generate_layout:
                                sheet = self._build_id_photo_sheet_extra(photo_canvas, copies_per_sheet, sheet_background, Image)
                                try:
                                    layout_output_path = os.path.join(
                                        target_dir,
                                        f'{self._sanitize_filename(image_name)}_{preset_key}_layout.{self._format_to_extension(output_format)}'
                                    )
                                    layout_final_path = self._resolve_output_path(layout_output_path, exist_strategy)
                                    if layout_final_path is not None:
                                        self._save_image(
                                            sheet,
                                            layout_final_path,
                                            output_format,
                                            quality=quality,
                                            background_color=sheet_background,
                                            keep_metadata=False,
                                            source_info={}
                                        )
                                        created_files.append({
                                            'name': os.path.basename(path),
                                            'save_path': layout_final_path,
                                            'width': sheet.width,
                                            'height': sheet.height,
                                            'preset': preset['label'],
                                            'copies_per_sheet': copies_per_sheet,
                                            'type': 'layout'
                                        })
                                finally:
                                    sheet.close()
                        finally:
                            photo_canvas.close()
                            if processed is not portrait:
                                processed.close()
                            portrait.close()
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            result = self._build_batch_result('证件照处理', target_dir, created_files, skipped_files, failed_files)
            result['preset'] = preset
            return result
        except Exception as e:
            print(f'Create id photos error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'证件照处理失败: {str(e)}'}

    def remove_background(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            tolerance = self._safe_int_extra(options.get('tolerance', 36), '容差必须为整数')
            feather = self._safe_int_extra(options.get('feather', 20), '羽化必须为整数')
            output_mode = str(options.get('output_mode', 'transparent') or 'transparent').lower()
            output_format = self._normalize_target_format(options.get('output_format', 'png'), allow_same=False)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            quality = self._normalize_quality(options.get('quality', 92), 92)
            create_subfolder = bool(options.get('create_subfolder', True))
            exist_strategy = self._normalize_exist_strategy_extra(options.get('exist_strategy', 'rename'))
            output_name_template = str(options.get('output_name_template', '{image_name}_bg_removed') or '{image_name}_bg_removed').strip()

            target_dir = os.path.join(output_dir, 'remove_background') if create_subfolder else output_dir
            os.makedirs(target_dir, exist_ok=True)

            created_files = []
            failed_files = []
            skipped_files = []

            for path in normalized_paths:
                if not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path), 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image).convert('RGBA')
                        processed = self._remove_plain_background_extra(working, tolerance, feather)
                        try:
                            result_image = processed
                            result_background = background_color
                            if output_mode == 'solid':
                                result_image = self._flatten_if_needed(processed, background_color)
                            else:
                                result_background = (255, 255, 255)
                                if output_format != 'PNG':
                                    output_format = 'PNG'

                            base_name = output_name_template.format(image_name=image_name)
                            file_name = self._sanitize_filename(base_name) or f'{image_name}_bg_removed'
                            output_path = os.path.join(target_dir, f'{file_name}.{self._format_to_extension(output_format)}')
                            final_path = self._resolve_output_path(output_path, exist_strategy)
                            if final_path is None:
                                skipped_files.append({'name': os.path.basename(path), 'reason': '同名文件已跳过'})
                                if result_image is not processed:
                                    result_image.close()
                                continue

                            self._save_image(
                                result_image,
                                final_path,
                                output_format,
                                quality=quality,
                                background_color=result_background,
                                keep_metadata=False,
                                source_info={}
                            )
                            created_files.append({
                                'name': os.path.basename(path),
                                'save_path': final_path,
                                'width': processed.width,
                                'height': processed.height,
                                'output_mode': output_mode,
                                'format': output_format
                            })
                            if result_image is not processed:
                                result_image.close()
                        finally:
                            processed.close()
                            working.close()
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            return self._build_batch_result('去背景', target_dir, created_files, skipped_files, failed_files)
        except Exception as e:
            print(f'Remove background error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'去背景失败: {str(e)}'}

    def process_metadata(self, file_paths, output_dir, options=None):
        options = options or {}
        try:
            deps = self._require_pillow_extra()
            Image = deps['Image']
            ImageOps = deps['ImageOps']
            normalized_paths = self._normalize_file_paths(file_paths)
            if not normalized_paths:
                return {'success': False, 'message': '请先选择至少一张图片'}
            if not output_dir:
                return {'success': False, 'message': '请选择输出目录'}

            action = str(options.get('action', 'strip') or 'strip').lower()
            if action not in ['strip', 'copy', 'export_report']:
                return {'success': False, 'message': '元数据处理动作仅支持 strip、copy、export_report'}

            output_format = self._normalize_target_format(options.get('output_format', 'same'))
            quality = self._normalize_quality(options.get('quality', 92), 92)
            background_color = self._parse_hex_color(options.get('background_color', '#FFFFFF'))
            create_subfolder = bool(options.get('create_subfolder', True))
            exist_strategy = self._normalize_exist_strategy_extra(options.get('exist_strategy', 'rename'))
            output_name_template = str(options.get('output_name_template', '{image_name}_metadata') or '{image_name}_metadata').strip()
            target_dir = os.path.join(output_dir, 'metadata_process') if create_subfolder else output_dir
            os.makedirs(target_dir, exist_ok=True)

            if action == 'export_report':
                report_items = []
                for path in normalized_paths:
                    if not os.path.exists(path):
                        report_items.append({
                            'path': path,
                            'name': os.path.basename(path),
                            'valid': False,
                            'message': '文件不存在'
                        })
                        continue

                    with Image.open(path) as image:
                        report_items.append({
                            'path': path,
                            'name': os.path.basename(path),
                            'valid': True,
                            'format': self._normalize_format_name(image.format or self._path_format(path)),
                            'size': {'width': image.width, 'height': image.height},
                            'mode': image.mode,
                            'metadata': self._extract_exif_map_extra(image),
                            'has_icc_profile': bool(image.info.get('icc_profile'))
                        })

                report_path = os.path.join(target_dir, 'image_metadata_report.json')
                with open(report_path, 'w', encoding='utf-8') as file_handle:
                    json.dump(report_items, file_handle, ensure_ascii=False, indent=2)
                return {
                    'success': True,
                    'message': '元数据报告已导出',
                    'output_dir': target_dir,
                    'created_count': 1,
                    'created_files': [{'name': os.path.basename(report_path), 'save_path': report_path}],
                    'skipped_files': [],
                    'failed_files': []
                }

            created_files = []
            skipped_files = []
            failed_files = []

            for path in normalized_paths:
                if not os.path.exists(path):
                    failed_files.append({'name': os.path.basename(path), 'reason': '文件不存在'})
                    continue

                image_name = os.path.splitext(os.path.basename(path))[0]
                try:
                    with Image.open(path) as source_image:
                        working = ImageOps.exif_transpose(source_image)
                        source_format = self._normalize_target_format(source_image.format or self._path_format(path))
                        resolved_format = self._resolve_output_format(output_format, source_format)
                        base_name = output_name_template.format(image_name=image_name, action=action)
                        file_name = self._sanitize_filename(base_name) or f'{image_name}_{action}'
                        output_path = os.path.join(target_dir, f'{file_name}.{self._format_to_extension(resolved_format)}')
                        final_path = self._resolve_output_path(output_path, exist_strategy)
                        if final_path is None:
                            skipped_files.append({'name': os.path.basename(path), 'reason': '同名文件已跳过'})
                            continue

                        self._save_image(
                            working,
                            final_path,
                            resolved_format,
                            quality=quality,
                            background_color=background_color,
                            keep_metadata=(action == 'copy'),
                            source_info=source_image.info
                        )
                        created_files.append({
                            'name': os.path.basename(path),
                            'save_path': final_path,
                            'action': action,
                            'format': resolved_format
                        })
                except Exception as image_error:
                    failed_files.append({'name': os.path.basename(path), 'reason': str(image_error)})

            return self._build_batch_result('元数据处理', target_dir, created_files, skipped_files, failed_files)
        except Exception as e:
            print(f'Process metadata error:\n{traceback.format_exc()}')
            return {'success': False, 'message': f'元数据处理失败: {str(e)}'}

    def _require_pillow_extra(self):
        self._ensure_vendor_path()
        try:
            from PIL import ExifTags, Image, ImageDraw, ImageFont, ImageOps
            return {
                'Image': Image,
                'ImageDraw': ImageDraw,
                'ImageFont': ImageFont,
                'ImageOps': ImageOps,
                'ExifTags': ExifTags
            }
        except ImportError as exc:
            raise RuntimeError('缺少 Pillow 依赖，请先安装 Pillow') from exc

    def _safe_int_extra(self, value, error_message):
        try:
            return int(value or 0)
        except (TypeError, ValueError) as exc:
            raise ValueError(error_message) from exc

    def _safe_float_extra(self, value, error_message, default=None):
        if value in [None, '']:
            return default
        try:
            return float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(error_message) from exc

    def _normalize_exist_strategy_extra(self, value):
        exist_strategy = str(value or 'rename').lower()
        if exist_strategy not in ['overwrite', 'rename', 'skip']:
            raise ValueError('同名文件策略仅支持 overwrite、rename、skip')
        return exist_strategy

    def _extract_exif_map_extra(self, image):
        exif_data = image.getexif() if hasattr(image, 'getexif') else None
        if not exif_data:
            return {}
        deps = self._require_pillow_extra()
        exif_tags = getattr(deps['ExifTags'], 'TAGS', {})
        result = {}
        for tag_id, value in exif_data.items():
            tag_name = exif_tags.get(tag_id, str(tag_id))
            if isinstance(value, bytes):
                try:
                    value = value.decode('utf-8', errors='ignore')
                except Exception:
                    value = str(value)
            elif not isinstance(value, (str, int, float, bool)):
                value = str(value)
            result[str(tag_name)] = value
        return result

    def _apply_watermark_extra(
        self,
        image,
        watermark_mode,
        text,
        watermark_image,
        opacity,
        font_size,
        color,
        margin,
        position,
        custom_x_ratio,
        custom_y_ratio,
        repeat,
        rotation,
        scale_percent
    ):
        deps = self._require_pillow_extra()
        Image = deps['Image']
        ImageDraw = deps['ImageDraw']
        ImageFont = deps['ImageFont']
        base = image.convert('RGBA')
        overlay = Image.new('RGBA', base.size, (255, 255, 255, 0))

        if watermark_mode == 'text':
            draw = ImageDraw.Draw(overlay)
            font = self._find_font_extra(ImageFont, font_size)
            fill = (*color, max(0, min(opacity, 100)) * 255 // 100)
            if repeat:
                step_x = max(int(font_size * 3), 120)
                step_y = max(int(font_size * 2.4), 100)
                for y in range(-base.height, base.height * 2, step_y):
                    for x in range(-base.width, base.width * 2, step_x):
                        draw.text((x, y), text, font=font, fill=fill)
                overlay = overlay.rotate(rotation, expand=False)
            else:
                text_box = draw.textbbox((0, 0), text, font=font)
                text_width = text_box[2] - text_box[0]
                text_height = text_box[3] - text_box[1]
                pos_x, pos_y = self._resolve_position_extra(
                    base.width,
                    base.height,
                    text_width,
                    text_height,
                    margin,
                    position,
                    custom_x_ratio,
                    custom_y_ratio
                )
                draw.text((pos_x, pos_y), text, font=font, fill=fill)
                if rotation:
                    overlay = overlay.rotate(rotation, expand=False)
        else:
            mark = watermark_image.copy()
            target_width = max(int(min(base.width, base.height) * max(scale_percent, 1) / 100), 40)
            scale = target_width / max(mark.width, 1)
            target_height = max(int(mark.height * scale), 1)
            mark = mark.resize((target_width, target_height), self._resample_mode(Image))
            alpha = mark.getchannel('A').point(lambda pixel: pixel * max(0, min(opacity, 100)) // 100)
            mark.putalpha(alpha)
            if rotation:
                mark = mark.rotate(rotation, expand=True)
            if repeat:
                step_x = max(mark.width + margin, 100)
                step_y = max(mark.height + margin, 100)
                for y in range(-mark.height, base.height + mark.height, step_y):
                    for x in range(-mark.width, base.width + mark.width, step_x):
                        overlay.alpha_composite(mark, (x, y))
            else:
                pos_x, pos_y = self._resolve_position_extra(
                    base.width,
                    base.height,
                    mark.width,
                    mark.height,
                    margin,
                    position,
                    custom_x_ratio,
                    custom_y_ratio
                )
                overlay.alpha_composite(mark, (pos_x, pos_y))
            mark.close()

        result = Image.alpha_composite(base, overlay)
        base.close()
        overlay.close()
        return result

    def _find_font_extra(self, ImageFont, font_size):
        candidates = [
            'arial.ttf',
            'msyh.ttc',
            'simhei.ttf',
            'simsun.ttc'
        ]
        for font_name in candidates:
            try:
                return ImageFont.truetype(font_name, font_size)
            except Exception:
                continue
        return ImageFont.load_default()

    def _resolve_position_extra(
        self,
        canvas_width,
        canvas_height,
        item_width,
        item_height,
        margin,
        position,
        custom_x_ratio=None,
        custom_y_ratio=None
    ):
        if position == 'custom':
            max_x = max(canvas_width - item_width, 0)
            max_y = max(canvas_height - item_height, 0)
            ratio_x = min(max(custom_x_ratio if custom_x_ratio is not None else 0.5, 0), 1)
            ratio_y = min(max(custom_y_ratio if custom_y_ratio is not None else 0.5, 0), 1)
            return int(round(max_x * ratio_x)), int(round(max_y * ratio_y))
        pos_map = {
            'top_left': (margin, margin),
            'top_center': ((canvas_width - item_width) // 2, margin),
            'top_right': (canvas_width - item_width - margin, margin),
            'center_left': (margin, (canvas_height - item_height) // 2),
            'center': ((canvas_width - item_width) // 2, (canvas_height - item_height) // 2),
            'center_right': (canvas_width - item_width - margin, (canvas_height - item_height) // 2),
            'bottom_left': (margin, canvas_height - item_height - margin),
            'bottom_center': ((canvas_width - item_width) // 2, canvas_height - item_height - margin),
            'bottom_right': (canvas_width - item_width - margin, canvas_height - item_height - margin)
        }
        x, y = pos_map.get(position, pos_map['bottom_right'])
        return max(x, 0), max(y, 0)

    def _build_crop_box_extra(
        self,
        width,
        height,
        crop_mode,
        anchor,
        ratio_text,
        crop_width,
        crop_height,
        custom_crop_width,
        custom_crop_height,
        margin_left,
        margin_top,
        margin_right,
        margin_bottom,
        custom_left_ratio=None,
        custom_top_ratio=None
    ):
        if crop_mode == 'margin':
            left = max(margin_left, 0)
            top = max(margin_top, 0)
            right = max(width - max(margin_right, 0), left + 1)
            bottom = max(height - max(margin_bottom, 0), top + 1)
            if right <= left or bottom <= top:
                raise ValueError('裁剪边距过大，已超出图片范围')
            return left, top, right, bottom

        if crop_mode == 'size':
            target_width = min(max(crop_width, 1), width)
            target_height = min(max(crop_height, 1), height)
        else:
            ratio_width, ratio_height = self._parse_ratio_extra(ratio_text)
            max_scale = min(width / ratio_width, height / ratio_height)
            requested_scales = [max_scale]
            if custom_crop_width > 0:
                requested_scales.append(custom_crop_width / ratio_width)
            if custom_crop_height > 0:
                requested_scales.append(custom_crop_height / ratio_height)
            scale = max(min(requested_scales), 1 / max(ratio_width, ratio_height))
            target_width = min(max(int(round(ratio_width * scale)), 1), width)
            target_height = min(max(int(round(ratio_height * scale)), 1), height)
            resolved_scale = min(target_width / ratio_width, target_height / ratio_height)
            target_width = min(max(int(round(ratio_width * resolved_scale)), 1), width)
            target_height = min(max(int(round(ratio_height * resolved_scale)), 1), height)

        return self._anchor_box_extra(
            width,
            height,
            target_width,
            target_height,
            anchor,
            custom_left_ratio,
            custom_top_ratio
        )

    def _parse_ratio_extra(self, ratio_text):
        if ':' not in ratio_text:
            raise ValueError('比例格式必须为 1:1、4:3、16:9 这类形式')
        width_text, height_text = ratio_text.split(':', 1)
        ratio_width = float(width_text)
        ratio_height = float(height_text)
        if ratio_width <= 0 or ratio_height <= 0:
            raise ValueError('比例必须大于 0')
        return ratio_width, ratio_height

    def _anchor_box_extra(
        self,
        width,
        height,
        target_width,
        target_height,
        anchor,
        custom_left_ratio=None,
        custom_top_ratio=None
    ):
        target_width = min(max(int(target_width), 1), width)
        target_height = min(max(int(target_height), 1), height)
        max_left = max(width - target_width, 0)
        max_top = max(height - target_height, 0)
        if anchor == 'custom' or custom_left_ratio is not None or custom_top_ratio is not None:
            ratio_x = min(max(custom_left_ratio if custom_left_ratio is not None else 0.5, 0), 1)
            ratio_y = min(max(custom_top_ratio if custom_top_ratio is not None else 0.5, 0), 1)
            left = int(round(max_left * ratio_x))
            top = int(round(max_top * ratio_y))
            return left, top, left + target_width, top + target_height
        x_map = {
            'left': 0,
            'top_left': 0,
            'bottom_left': 0,
            'center': (width - target_width) // 2,
            'top': (width - target_width) // 2,
            'bottom': (width - target_width) // 2,
            'right': width - target_width,
            'top_right': width - target_width,
            'bottom_right': width - target_width
        }
        y_map = {
            'top': 0,
            'top_left': 0,
            'top_right': 0,
            'center': (height - target_height) // 2,
            'left': (height - target_height) // 2,
            'right': (height - target_height) // 2,
            'bottom': height - target_height,
            'bottom_left': height - target_height,
            'bottom_right': height - target_height
        }
        left = max(x_map.get(anchor, x_map['center']), 0)
        top = max(y_map.get(anchor, y_map['center']), 0)
        return left, top, left + target_width, top + target_height

    def _remove_plain_background_extra(self, image, tolerance, feather):
        rgba_image = image.convert('RGBA')
        pixels = rgba_image.load()
        background = self._sample_background_color_extra(rgba_image)
        width, height = rgba_image.size
        max_distance = max(int(tolerance), 0)
        feather_distance = max(int(feather), 0)

        for y in range(height):
            for x in range(width):
                r, g, b, a = pixels[x, y]
                distance = self._color_distance_extra((r, g, b), background)
                if distance <= max_distance:
                    pixels[x, y] = (r, g, b, 0)
                elif feather_distance > 0 and distance < max_distance + feather_distance:
                    alpha_ratio = (distance - max_distance) / feather_distance
                    pixels[x, y] = (r, g, b, int(a * alpha_ratio))
        return rgba_image

    def _sample_background_color_extra(self, image):
        width, height = image.size
        points = [
            (0, 0),
            (max(width - 1, 0), 0),
            (0, max(height - 1, 0)),
            (max(width - 1, 0), max(height - 1, 0)),
            (width // 2, 0),
            (width // 2, max(height - 1, 0)),
            (0, height // 2),
            (max(width - 1, 0), height // 2)
        ]
        samples = [image.getpixel(point)[:3] for point in points]
        red = sum(item[0] for item in samples) // len(samples)
        green = sum(item[1] for item in samples) // len(samples)
        blue = sum(item[2] for item in samples) // len(samples)
        return red, green, blue

    def _color_distance_extra(self, color_a, color_b):
        return math.sqrt(sum((int(value_a) - int(value_b)) ** 2 for value_a, value_b in zip(color_a, color_b)))

    def _build_id_photo_canvas_extra(self, portrait, target_width, target_height, background_color, Image):
        canvas = Image.new('RGBA', (target_width, target_height), (*background_color, 255))
        max_subject_width = int(target_width * 0.86)
        max_subject_height = int(target_height * 0.90)
        scale = min(max_subject_width / max(portrait.width, 1), max_subject_height / max(portrait.height, 1))
        scaled_width = max(int(portrait.width * scale), 1)
        scaled_height = max(int(portrait.height * scale), 1)
        subject = portrait.resize((scaled_width, scaled_height), self._resample_mode(Image))
        try:
            offset_x = (target_width - scaled_width) // 2
            offset_y = target_height - scaled_height
            canvas.alpha_composite(subject, (offset_x, max(offset_y, 0)))
        finally:
            subject.close()
        return canvas

    def _build_id_photo_sheet_extra(self, photo_image, copies_per_sheet, sheet_background, Image):
        columns = 2 if copies_per_sheet <= 4 else 4
        rows = math.ceil(copies_per_sheet / columns)
        padding = 50
        gap = 24
        sheet_width = padding * 2 + columns * photo_image.width + max(columns - 1, 0) * gap
        sheet_height = padding * 2 + rows * photo_image.height + max(rows - 1, 0) * gap
        sheet = Image.new('RGBA', (sheet_width, sheet_height), (*sheet_background, 255))
        for index in range(copies_per_sheet):
            row = index // columns
            col = index % columns
            x = padding + col * (photo_image.width + gap)
            y = padding + row * (photo_image.height + gap)
            sheet.alpha_composite(photo_image.convert('RGBA'), (x, y))
        return sheet
