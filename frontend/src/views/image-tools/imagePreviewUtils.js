const clamp = (value, min, max) => {
  return Math.min(Math.max(value, min), max)
}

export const parseHexColor = (value, fallback = '#FFFFFF') => {
  const source = typeof value === 'string' && value.trim() ? value.trim() : fallback
  let hex = source.replace('#', '')
  if (hex.length === 3) {
    hex = hex.split('').map((char) => `${char}${char}`).join('')
  }
  if (!/^[0-9a-fA-F]{6}$/.test(hex)) {
    hex = fallback.replace('#', '')
  }
  return [
    Number.parseInt(hex.slice(0, 2), 16),
    Number.parseInt(hex.slice(2, 4), 16),
    Number.parseInt(hex.slice(4, 6), 16)
  ]
}

export const colorToCss = (value, fallback = '#FFFFFF') => {
  const [r, g, b] = parseHexColor(value, fallback)
  return `rgb(${r}, ${g}, ${b})`
}

export const createCanvas = (width, height) => {
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(width))
  canvas.height = Math.max(1, Math.round(height))
  return canvas
}

export const getRenderSize = (width, height, maxWidth = 520, maxHeight = 360) => {
  const safeWidth = Math.max(Number(width) || 1, 1)
  const safeHeight = Math.max(Number(height) || 1, 1)
  const scale = Math.min(maxWidth / safeWidth, maxHeight / safeHeight, 1)
  return {
    width: Math.max(1, Math.round(safeWidth * scale)),
    height: Math.max(1, Math.round(safeHeight * scale)),
    scale
  }
}

export const resolveRatioCropSize = (sourceWidth, sourceHeight, aspectRatio, customCropWidth, customCropHeight) => {
  const safeWidth = Math.max(Number(sourceWidth) || 1, 1)
  const safeHeight = Math.max(Number(sourceHeight) || 1, 1)
  const [ratioWidthText = '1', ratioHeightText = '1'] = String(aspectRatio || '1:1').split(':')
  const ratioWidth = Math.max(Number(ratioWidthText) || 1, 0.01)
  const ratioHeight = Math.max(Number(ratioHeightText) || 1, 0.01)
  const maxScale = Math.min(safeWidth / ratioWidth, safeHeight / ratioHeight)
  const requestedScales = [maxScale]
  const requestedWidth = Number(customCropWidth)
  const requestedHeight = Number(customCropHeight)

  if (Number.isFinite(requestedWidth) && requestedWidth > 0) {
    requestedScales.push(requestedWidth / ratioWidth)
  }
  if (Number.isFinite(requestedHeight) && requestedHeight > 0) {
    requestedScales.push(requestedHeight / ratioHeight)
  }

  const scale = Math.max(Math.min(...requestedScales), 1 / Math.max(ratioWidth, ratioHeight))
  let targetWidth = clamp(Math.round(ratioWidth * scale), 1, safeWidth)
  let targetHeight = clamp(Math.round(ratioHeight * scale), 1, safeHeight)
  const resolvedScale = Math.min(targetWidth / ratioWidth, targetHeight / ratioHeight)
  targetWidth = clamp(Math.round(ratioWidth * resolvedScale), 1, safeWidth)
  targetHeight = clamp(Math.round(ratioHeight * resolvedScale), 1, safeHeight)
  return { width: targetWidth, height: targetHeight, ratioWidth, ratioHeight }
}

export const drawCheckerboard = (ctx, width, height, cellSize = 12) => {
  ctx.save()
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, width, height)
  ctx.fillStyle = '#edf2f7'
  for (let y = 0; y < height; y += cellSize) {
    for (let x = 0; x < width; x += cellSize) {
      if (((x / cellSize) + (y / cellSize)) % 2 === 0) {
        ctx.fillRect(x, y, cellSize, cellSize)
      }
    }
  }
  ctx.restore()
}

export const drawContainImage = (ctx, image, width, height, backgroundColor = null) => {
  if (backgroundColor) {
    ctx.save()
    ctx.fillStyle = backgroundColor
    ctx.fillRect(0, 0, width, height)
    ctx.restore()
  }

  const scale = Math.min(width / image.width, height / image.height)
  const drawWidth = image.width * scale
  const drawHeight = image.height * scale
  const offsetX = (width - drawWidth) / 2
  const offsetY = (height - drawHeight) / 2
  ctx.drawImage(image, offsetX, offsetY, drawWidth, drawHeight)
}

export const drawCoverImage = (ctx, image, width, height) => {
  const scale = Math.max(width / image.width, height / image.height)
  const drawWidth = image.width * scale
  const drawHeight = image.height * scale
  const offsetX = (width - drawWidth) / 2
  const offsetY = (height - drawHeight) / 2
  ctx.drawImage(image, offsetX, offsetY, drawWidth, drawHeight)
}

export const buildCropBox = ({
  width,
  height,
  cropMode,
  aspectRatio,
  cropWidth,
  cropHeight,
  marginLeft,
  marginTop,
  marginRight,
  marginBottom,
  anchor,
  customLeftRatio,
  customTopRatio,
  customCropWidth,
  customCropHeight
}) => {
  const sourceWidth = Math.max(Number(width) || 1, 1)
  const sourceHeight = Math.max(Number(height) || 1, 1)

  if (cropMode === 'margin') {
    const left = clamp(Number(marginLeft) || 0, 0, sourceWidth - 1)
    const top = clamp(Number(marginTop) || 0, 0, sourceHeight - 1)
    const right = clamp(sourceWidth - (Number(marginRight) || 0), left + 1, sourceWidth)
    const bottom = clamp(sourceHeight - (Number(marginBottom) || 0), top + 1, sourceHeight)
    return { left, top, right, bottom, width: right - left, height: bottom - top }
  }

  let targetWidth = sourceWidth
  let targetHeight = sourceHeight
  if (cropMode === 'size') {
    targetWidth = clamp(Number(cropWidth) || 1, 1, sourceWidth)
    targetHeight = clamp(Number(cropHeight) || 1, 1, sourceHeight)
  } else {
    const ratioCropSize = resolveRatioCropSize(sourceWidth, sourceHeight, aspectRatio, customCropWidth, customCropHeight)
    targetWidth = ratioCropSize.width
    targetHeight = ratioCropSize.height
  }

  const xMap = {
    left: 0,
    top_left: 0,
    bottom_left: 0,
    center: (sourceWidth - targetWidth) / 2,
    top: (sourceWidth - targetWidth) / 2,
    bottom: (sourceWidth - targetWidth) / 2,
    right: sourceWidth - targetWidth,
    top_right: sourceWidth - targetWidth,
    bottom_right: sourceWidth - targetWidth
  }
  const yMap = {
    top: 0,
    top_left: 0,
    top_right: 0,
    center: (sourceHeight - targetHeight) / 2,
    left: (sourceHeight - targetHeight) / 2,
    right: (sourceHeight - targetHeight) / 2,
    bottom: sourceHeight - targetHeight,
    bottom_left: sourceHeight - targetHeight,
    bottom_right: sourceHeight - targetHeight
  }

  const hasCustomPosition = anchor === 'custom' || customLeftRatio !== undefined || customTopRatio !== undefined
  const maxOffsetX = Math.max(sourceWidth - targetWidth, 0)
  const maxOffsetY = Math.max(sourceHeight - targetHeight, 0)
  const left = hasCustomPosition
    ? clamp(
        Math.round(clamp(Number(customLeftRatio ?? 0.5), 0, 1) * maxOffsetX),
        0,
        maxOffsetX
      )
    : clamp(Math.round(xMap[anchor] ?? xMap.center), 0, maxOffsetX)
  const top = hasCustomPosition
    ? clamp(
        Math.round(clamp(Number(customTopRatio ?? 0.5), 0, 1) * maxOffsetY),
        0,
        maxOffsetY
      )
    : clamp(Math.round(yMap[anchor] ?? yMap.center), 0, maxOffsetY)
  return {
    left,
    top,
    right: left + targetWidth,
    bottom: top + targetHeight,
    width: targetWidth,
    height: targetHeight
  }
}

const resolveWatermarkPosition = (canvasWidth, canvasHeight, itemWidth, itemHeight, margin, position, customXRatio, customYRatio) => {
  if (position === 'custom') {
    const availableX = Math.max(canvasWidth - itemWidth, 0)
    const availableY = Math.max(canvasHeight - itemHeight, 0)
    return [
      clamp(Math.round(clamp(Number(customXRatio ?? 0.5), 0, 1) * availableX), 0, availableX),
      clamp(Math.round(clamp(Number(customYRatio ?? 0.5), 0, 1) * availableY), 0, availableY)
    ]
  }
  const posMap = {
    top_left: [margin, margin],
    top_center: [(canvasWidth - itemWidth) / 2, margin],
    top_right: [canvasWidth - itemWidth - margin, margin],
    center_left: [margin, (canvasHeight - itemHeight) / 2],
    center: [(canvasWidth - itemWidth) / 2, (canvasHeight - itemHeight) / 2],
    center_right: [canvasWidth - itemWidth - margin, (canvasHeight - itemHeight) / 2],
    bottom_left: [margin, canvasHeight - itemHeight - margin],
    bottom_center: [(canvasWidth - itemWidth) / 2, canvasHeight - itemHeight - margin],
    bottom_right: [canvasWidth - itemWidth - margin, canvasHeight - itemHeight - margin]
  }
  const [x, y] = posMap[position] || posMap.bottom_right
  return [Math.max(x, 0), Math.max(y, 0)]
}

const drawRepeatedText = (ctx, text, width, height, fontSize, rotation) => {
  const stepX = Math.max(fontSize * 3, 120)
  const stepY = Math.max(fontSize * 2.4, 100)
  ctx.save()
  ctx.translate(width / 2, height / 2)
  ctx.rotate((rotation * Math.PI) / 180)
  ctx.translate(-width / 2, -height / 2)
  for (let y = -height; y < height * 2; y += stepY) {
    for (let x = -width; x < width * 2; x += stepX) {
      ctx.fillText(text, x, y)
    }
  }
  ctx.restore()
}

export const renderWatermarkPreview = (canvas, image, options, watermarkImage = null) => {
  const renderSize = getRenderSize(image.width, image.height)
  canvas.width = renderSize.width
  canvas.height = renderSize.height
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  drawCheckerboard(ctx, canvas.width, canvas.height)
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height)

  const opacity = clamp(Number(options.opacity) || 0, 0, 100) / 100
  const margin = Math.max(Number(options.margin) || 0, 0)
  const rotation = Number(options.rotation) || 0
  const position = options.position || 'bottom_right'
  const repeat = Boolean(options.repeat)
  const customXRatio = options.customXRatio
  const customYRatio = options.customYRatio

  if (options.watermarkMode === 'image' && watermarkImage) {
    const minSide = Math.min(canvas.width, canvas.height)
    const targetWidth = Math.max((minSide * clamp(Number(options.scalePercent) || 20, 5, 80)) / 100, 40)
    const scale = targetWidth / Math.max(watermarkImage.width, 1)
    const targetHeight = Math.max(watermarkImage.height * scale, 1)
    const markCanvas = createCanvas(targetWidth, targetHeight)
    const markCtx = markCanvas.getContext('2d')
    markCtx.globalAlpha = opacity
    markCtx.drawImage(watermarkImage, 0, 0, targetWidth, targetHeight)

    if (repeat) {
      const stepX = Math.max(markCanvas.width + margin, 100)
      const stepY = Math.max(markCanvas.height + margin, 100)
      for (let y = -markCanvas.height; y < canvas.height + markCanvas.height; y += stepY) {
        for (let x = -markCanvas.width; x < canvas.width + markCanvas.width; x += stepX) {
          ctx.save()
          ctx.translate(x + markCanvas.width / 2, y + markCanvas.height / 2)
          ctx.rotate((rotation * Math.PI) / 180)
          ctx.drawImage(markCanvas, -markCanvas.width / 2, -markCanvas.height / 2)
          ctx.restore()
        }
      }
    } else {
      const [x, y] = resolveWatermarkPosition(
        canvas.width,
        canvas.height,
        markCanvas.width,
        markCanvas.height,
        margin,
        position,
        customXRatio,
        customYRatio
      )
      ctx.save()
      ctx.translate(x + markCanvas.width / 2, y + markCanvas.height / 2)
      ctx.rotate((rotation * Math.PI) / 180)
      ctx.drawImage(markCanvas, -markCanvas.width / 2, -markCanvas.height / 2)
      ctx.restore()
      return {
        canvasWidth: canvas.width,
        canvasHeight: canvas.height,
        watermarkBounds: {
          x,
          y,
          width: markCanvas.width,
          height: markCanvas.height
        }
      }
    }
    return
  }

  const fontSize = clamp(Number(options.fontSize) || 36, 12, 300)
  const [r, g, b] = parseHexColor(options.color, '#FFFFFF')
  ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${opacity})`
  ctx.font = `${fontSize}px "Microsoft YaHei", Arial, sans-serif`
  ctx.textBaseline = 'top'

  const text = String(options.watermarkText || '').trim() || '仅供演示'
  if (repeat) {
    drawRepeatedText(ctx, text, canvas.width, canvas.height, fontSize, rotation)
  } else {
    const metrics = ctx.measureText(text)
    const textWidth = metrics.width
    const textHeight = Math.max(fontSize, fontSize * 1.2)
    const [x, y] = resolveWatermarkPosition(
      canvas.width,
      canvas.height,
      textWidth,
      textHeight,
      margin,
      position,
      customXRatio,
      customYRatio
    )
    ctx.save()
    ctx.translate(x + textWidth / 2, y + textHeight / 2)
    ctx.rotate((rotation * Math.PI) / 180)
    ctx.fillText(text, -textWidth / 2, -textHeight / 2)
    ctx.restore()
  }
}

const sampleBackgroundColor = (pixels, width, height) => {
  const points = [
    [0, 0],
    [width - 1, 0],
    [0, height - 1],
    [width - 1, height - 1],
    [Math.floor(width / 2), 0],
    [Math.floor(width / 2), height - 1],
    [0, Math.floor(height / 2)],
    [width - 1, Math.floor(height / 2)]
  ]

  const total = [0, 0, 0]
  points.forEach(([x, y]) => {
    const index = (y * width + x) * 4
    total[0] += pixels[index]
    total[1] += pixels[index + 1]
    total[2] += pixels[index + 2]
  })
  return total.map((value) => Math.round(value / points.length))
}

const colorDistance = (r1, g1, b1, r2, g2, b2) => {
  return Math.sqrt(((r1 - r2) ** 2) + ((g1 - g2) ** 2) + ((b1 - b2) ** 2))
}

export const buildRemovedBackgroundCanvas = (image, options = {}, renderLimit = { maxWidth: 520, maxHeight: 360 }) => {
  const renderSize = getRenderSize(image.width, image.height, renderLimit.maxWidth, renderLimit.maxHeight)
  const canvas = createCanvas(renderSize.width, renderSize.height)
  const ctx = canvas.getContext('2d')
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height)

  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height)
  const pixels = imageData.data
  const [bgR, bgG, bgB] = sampleBackgroundColor(pixels, canvas.width, canvas.height)
  const tolerance = Math.max(Number(options.tolerance) || 36, 0)
  const feather = Math.max(Number(options.feather) || 20, 0)

  for (let index = 0; index < pixels.length; index += 4) {
    const distance = colorDistance(pixels[index], pixels[index + 1], pixels[index + 2], bgR, bgG, bgB)
    if (distance <= tolerance) {
      pixels[index + 3] = 0
    } else if (feather > 0 && distance < tolerance + feather) {
      const alphaRatio = (distance - tolerance) / feather
      pixels[index + 3] = Math.round(pixels[index + 3] * alphaRatio)
    }
  }
  ctx.putImageData(imageData, 0, 0)

  if (options.outputMode === 'solid') {
    const outputCanvas = createCanvas(canvas.width, canvas.height)
    const outputCtx = outputCanvas.getContext('2d')
    outputCtx.fillStyle = colorToCss(options.backgroundColor, '#FFFFFF')
    outputCtx.fillRect(0, 0, outputCanvas.width, outputCanvas.height)
    outputCtx.drawImage(canvas, 0, 0)
    return outputCanvas
  }

  return canvas
}

export const renderRemoveBackgroundPreview = (canvas, image, options = {}) => {
  const resultCanvas = buildRemovedBackgroundCanvas(image, options)
  canvas.width = resultCanvas.width
  canvas.height = resultCanvas.height
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  if (options.outputMode === 'transparent') {
    drawCheckerboard(ctx, canvas.width, canvas.height)
  }
  ctx.drawImage(resultCanvas, 0, 0)
}

export const renderIdPhotoPreview = (photoCanvas, layoutCanvas, image, options = {}) => {
  const processedCanvas = options.removeBackground
    ? buildRemovedBackgroundCanvas(image, options, { maxWidth: 420, maxHeight: 520 })
    : (() => {
        const sourceCanvas = createCanvas(...Object.values(getRenderSize(image.width, image.height, 420, 520)).slice(0, 2))
        const sourceCtx = sourceCanvas.getContext('2d')
        drawCheckerboard(sourceCtx, sourceCanvas.width, sourceCanvas.height)
        sourceCtx.drawImage(image, 0, 0, sourceCanvas.width, sourceCanvas.height)
        return sourceCanvas
      })()

  const targetWidth = Math.max(Number(options.targetWidth) || 295, 60)
  const targetHeight = Math.max(Number(options.targetHeight) || 413, 60)
  const photoSize = getRenderSize(targetWidth, targetHeight, 260, 360)
  photoCanvas.width = photoSize.width
  photoCanvas.height = photoSize.height
  const photoCtx = photoCanvas.getContext('2d')
  photoCtx.fillStyle = colorToCss(options.backgroundColor, '#1E90FF')
  photoCtx.fillRect(0, 0, photoCanvas.width, photoCanvas.height)

  const maxSubjectWidth = photoCanvas.width * 0.86
  const maxSubjectHeight = photoCanvas.height * 0.9
  const scale = Math.min(maxSubjectWidth / processedCanvas.width, maxSubjectHeight / processedCanvas.height)
  const drawWidth = processedCanvas.width * scale
  const drawHeight = processedCanvas.height * scale
  const offsetX = (photoCanvas.width - drawWidth) / 2
  const offsetY = photoCanvas.height - drawHeight
  photoCtx.drawImage(processedCanvas, offsetX, Math.max(offsetY, 0), drawWidth, drawHeight)

  const copies = Math.max(Number(options.copiesPerSheet) || 8, 1)
  const columns = copies <= 4 ? 2 : 4
  const rows = Math.ceil(copies / columns)
  const padding = 26
  const gap = 14
  layoutCanvas.width = padding * 2 + columns * photoCanvas.width + Math.max(columns - 1, 0) * gap
  layoutCanvas.height = padding * 2 + rows * photoCanvas.height + Math.max(rows - 1, 0) * gap
  const layoutCtx = layoutCanvas.getContext('2d')
  layoutCtx.fillStyle = colorToCss(options.sheetBackgroundColor, '#FFFFFF')
  layoutCtx.fillRect(0, 0, layoutCanvas.width, layoutCanvas.height)
  for (let index = 0; index < copies; index += 1) {
    const row = Math.floor(index / columns)
    const column = index % columns
    const x = padding + column * (photoCanvas.width + gap)
    const y = padding + row * (photoCanvas.height + gap)
    layoutCtx.drawImage(photoCanvas, x, y)
  }
}

export const renderCollagePreview = (canvas, previews, options = {}) => {
  const images = Array.isArray(previews) ? previews.filter((item) => item?.image) : []
  if (images.length < 2) return

  const layoutMode = options.layoutMode || 'grid'
  let columns = Math.max(Number(options.columns) || 3, 1)
  const cellWidth = Math.max(Number(options.cellWidth) || 600, 50)
  const cellHeight = Math.max(Number(options.cellHeight) || 600, 50)
  const gap = Math.max(Number(options.gap) || 0, 0)
  const padding = Math.max(Number(options.padding) || 0, 0)
  const fillMode = options.fillMode || 'contain'

  const count = images.length
  let rows = 1
  if (layoutMode === 'horizontal') {
    columns = count
  } else if (layoutMode === 'vertical') {
    columns = 1
    rows = count
  } else {
    rows = Math.ceil(count / columns)
  }
  if (layoutMode !== 'grid') {
    rows = Math.ceil(count / columns)
  }

  const renderSize = getRenderSize(
    padding * 2 + columns * cellWidth + Math.max(columns - 1, 0) * gap,
    padding * 2 + rows * cellHeight + Math.max(rows - 1, 0) * gap,
    720,
    460
  )
  canvas.width = renderSize.width
  canvas.height = renderSize.height
  const scale = renderSize.width / (padding * 2 + columns * cellWidth + Math.max(columns - 1, 0) * gap)
  const scaledGap = gap * scale
  const scaledPadding = padding * scale
  const scaledCellWidth = cellWidth * scale
  const scaledCellHeight = cellHeight * scale

  const ctx = canvas.getContext('2d')
  ctx.fillStyle = colorToCss(options.backgroundColor, '#FFFFFF')
  ctx.fillRect(0, 0, canvas.width, canvas.height)

  images.forEach((item, index) => {
    const row = Math.floor(index / columns)
    const column = index % columns
    const x = scaledPadding + column * (scaledCellWidth + scaledGap)
    const y = scaledPadding + row * (scaledCellHeight + scaledGap)

    ctx.save()
    ctx.beginPath()
    ctx.rect(x, y, scaledCellWidth, scaledCellHeight)
    ctx.clip()
    if (fillMode === 'cover') {
      const scaleValue = Math.max(scaledCellWidth / item.image.width, scaledCellHeight / item.image.height)
      const drawWidth = item.image.width * scaleValue
      const drawHeight = item.image.height * scaleValue
      ctx.drawImage(item.image, x + (scaledCellWidth - drawWidth) / 2, y + (scaledCellHeight - drawHeight) / 2, drawWidth, drawHeight)
    } else {
      const scaleValue = Math.min(scaledCellWidth / item.image.width, scaledCellHeight / item.image.height)
      const drawWidth = item.image.width * scaleValue
      const drawHeight = item.image.height * scaleValue
      ctx.drawImage(item.image, x + (scaledCellWidth - drawWidth) / 2, y + (scaledCellHeight - drawHeight) / 2, drawWidth, drawHeight)
    }
    ctx.restore()
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)'
    ctx.strokeRect(x, y, scaledCellWidth, scaledCellHeight)
  })
}
