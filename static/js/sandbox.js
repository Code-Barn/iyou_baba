/**
 * sandbox.js — Konva-powered interactive sticker sandbox for iyou_baba.
 * Allows instant testing of sticker drag, rotate, scale, layering, and composition.
 */

(function () {
  'use strict';

  let stage = null;
  let layer = null;
  let tr = null;
  let selectedNode = null;

  function initSandbox(containerId = 'sandbox-container') {
    const container = document.getElementById(containerId);
    if (!container) return;

    if (typeof Konva === 'undefined') {
      console.warn('Konva library not detected; waiting or checking CDN fallback.');
      setTimeout(() => initSandbox(containerId), 200);
      return;
    }

    const width = container.clientWidth || 600;
    const height = container.clientHeight || 450;

    stage = new Konva.Stage({
      container: containerId,
      width: width,
      height: height,
    });

    layer = new Konva.Layer();
    stage.add(layer);

    // Selection Transformer
    tr = new Konva.Transformer({
      rotateAnchorOffset: 25,
      enabledAnchors: ['top-left', 'top-right', 'bottom-left', 'bottom-right'],
      boundBoxFunc: (oldBox, newBox) => {
        if (Math.abs(newBox.width) < 20 || Math.abs(newBox.height) < 20) {
          return oldBox;
        }
        return newBox;
      },
      anchorStroke: '#3B82F6',
      anchorFill: '#FFFFFF',
      anchorSize: 10,
      borderStroke: '#3B82F6',
      borderDash: [4, 4],
    });
    layer.add(tr);

    // Deselect when clicking on empty stage background
    stage.on('click tap', (e) => {
      if (e.target === stage) {
        deselectNode();
      }
    });

    // Resize handling
    window.addEventListener('resize', () => {
      if (!stage || !container) return;
      const newWidth = container.clientWidth || 600;
      stage.width(newWidth);
      stage.batchDraw();
    });

    // Keyboard shortcuts (Delete, Escape)
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Delete' || e.key === 'Backspace') {
        const activeTag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
        if (activeTag !== 'input' && activeTag !== 'textarea') {
          deleteSelected();
        }
      } else if (e.key === 'Escape') {
        deselectNode();
      }
    });

    console.log('Jolly Baba Konva Sandbox initialized successfully.');
  }

  function selectNode(node) {
    selectedNode = node;
    tr.nodes([node]);
    layer.batchDraw();
    updateControlsUI();
  }

  function deselectNode() {
    selectedNode = null;
    tr.nodes([]);
    layer.batchDraw();
    updateControlsUI();
  }

  function updateControlsUI() {
    const btnDelete = document.getElementById('sandbox-btn-delete');
    const btnRotate = document.getElementById('sandbox-btn-rotate');
    const btnForward = document.getElementById('sandbox-btn-forward');
    const btnBackward = document.getElementById('sandbox-btn-backward');

    const hasSelection = selectedNode !== null;
    [btnDelete, btnRotate, btnForward, btnBackward].forEach(btn => {
      if (btn) {
        btn.disabled = !hasSelection;
        btn.classList.toggle('opacity-50', !hasSelection);
        btn.classList.toggle('cursor-not-allowed', !hasSelection);
      }
    });
  }

  function base64ToUint8Array(base64) {
    const binaryString = atob(base64);
    const len = binaryString.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes;
  }

  function addStickerToCanvas(svgOrImgUrl, title = 'Sticker', metadata = {}) {
    if (!stage || !layer) {
      initSandbox();
      if (!stage) return;
    }

    // Check if asset is an animated GIF
    const isGifUrl = typeof svgOrImgUrl === 'string' && (
      svgOrImgUrl.includes('.gif') ||
      svgOrImgUrl.includes('data:image/gif') ||
      svgOrImgUrl.includes('image/gif') ||
      Boolean(metadata.is_animated) ||
      metadata.mime_type === 'image/gif'
    );

    const GifReaderClass = (typeof omggif !== 'undefined' && omggif.GifReader) ||
                           (typeof GifReader !== 'undefined' ? GifReader : null);

    if (isGifUrl && GifReaderClass) {
      // Attempt omggif frame-accurate animated playback
      extractGifBytes(svgOrImgUrl)
        .then((bytes) => {
          if (!bytes || bytes.length === 0) throw new Error('Empty GIF bytes');
          renderAnimatedGif(bytes, title);
        })
        .catch((err) => {
          console.warn('omggif processing failed; falling back to standard Image:', err);
          renderStaticOrNativeImage(svgOrImgUrl, title);
        });
      return;
    }

    renderStaticOrNativeImage(svgOrImgUrl, title);
  }

  function extractGifBytes(src) {
    return new Promise((resolve, reject) => {
      // Case 1: SVG wrapping base64 GIF
      if (src.startsWith('<svg') && src.includes('data:image/gif;base64,')) {
        const match = src.match(/href=["']data:image\/gif;base64,([^"']+)["']/);
        if (match && match[1]) {
          return resolve(base64ToUint8Array(match[1]));
        }
      }

      // Case 2: Direct data URI
      if (src.startsWith('data:image/gif;base64,')) {
        const b64 = src.replace('data:image/gif;base64,', '');
        return resolve(base64ToUint8Array(b64));
      }

      // Case 3: URL (Blossom or local static)
      fetch(src)
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          return res.arrayBuffer();
        })
        .then((buf) => resolve(new Uint8Array(buf)))
        .catch(reject);
    });
  }

  function renderAnimatedGif(uint8Array, title) {
    const GifReaderClass = (typeof omggif !== 'undefined' && omggif.GifReader) ||
                           (typeof GifReader !== 'undefined' ? GifReader : null);
    if (!GifReaderClass) return;

    const reader = new GifReaderClass(uint8Array);
    const numFrames = reader.numFrames();
    const gifW = reader.width || 128;
    const gifH = reader.height || 128;

    const offscreenCanvas = document.createElement('canvas');
    offscreenCanvas.width = gifW;
    offscreenCanvas.height = gifH;
    const offscreenCtx = offscreenCanvas.getContext('2d');
    const imageData = offscreenCtx.createImageData(gifW, gifH);

    // Initial frame 0
    reader.decodeAndBlitFrameRGBA(0, imageData.data);
    offscreenCtx.putImageData(imageData, 0, 0);

    const defaultSize = 120;
    const aspectRatio = gifW / (gifH || 1);
    const width = aspectRatio >= 1 ? defaultSize : defaultSize * aspectRatio;
    const height = aspectRatio >= 1 ? defaultSize / aspectRatio : defaultSize;

    const centerX = (stage.width() - width) / 2 + (Math.random() * 40 - 20);
    const centerY = (stage.height() - height) / 2 + (Math.random() * 40 - 20);

    const konvaImage = new Konva.Image({
      x: Math.max(10, centerX),
      y: Math.max(10, centerY),
      image: offscreenCanvas,
      width: width,
      height: height,
      draggable: true,
      name: 'sticker-item',
    });

    let currentFrame = 0;
    let animActive = true;
    let lastSwitchTime = performance.now();

    function animLoop(now) {
      if (!animActive || !konvaImage.getStage()) return;
      if (window.babaMotionPaused) {
        requestAnimationFrame(animLoop);
        return;
      }
      const frameInfo = reader.frameInfo(currentFrame);
      const delayMs = Math.max(20, (frameInfo.delay || 10) * 10);

      if (now - lastSwitchTime >= delayMs) {
        currentFrame = (currentFrame + 1) % numFrames;
        reader.decodeAndBlitFrameRGBA(currentFrame, imageData.data);
        offscreenCtx.putImageData(imageData, 0, 0);
        layer.batchDraw();
        lastSwitchTime = now;
      }
      requestAnimationFrame(animLoop);
    }
    requestAnimationFrame(animLoop);

    konvaImage.on('destroy', () => {
      animActive = false;
    });

    konvaImage.on('click tap', (e) => {
      e.cancelBubble = true;
      selectNode(konvaImage);
    });

    konvaImage.on('dragstart', () => {
      selectNode(konvaImage);
    });

    layer.add(konvaImage);
    tr.moveToTop();
    selectNode(konvaImage);
    layer.batchDraw();

    if (window.babaDesk) {
      window.babaDesk.showToast(`Placed animated "${title}" (${numFrames} frames)`, 'info');
    }
  }

  function renderStaticOrNativeImage(svgOrImgUrl, title) {
    const imageObj = new Image();
    imageObj.crossOrigin = 'Anonymous';

    imageObj.onload = function () {
      const defaultSize = 120;
      const aspectRatio = imageObj.width / (imageObj.height || 1);
      const width = aspectRatio >= 1 ? defaultSize : defaultSize * aspectRatio;
      const height = aspectRatio >= 1 ? defaultSize / aspectRatio : defaultSize;

      const centerX = (stage.width() - width) / 2 + (Math.random() * 40 - 20);
      const centerY = (stage.height() - height) / 2 + (Math.random() * 40 - 20);

      const konvaImage = new Konva.Image({
        x: Math.max(10, centerX),
        y: Math.max(10, centerY),
        image: imageObj,
        width: width,
        height: height,
        draggable: true,
        name: 'sticker-item',
      });

      konvaImage.on('click tap', (e) => {
        e.cancelBubble = true;
        selectNode(konvaImage);
      });

      konvaImage.on('dragstart', () => {
        selectNode(konvaImage);
      });

      layer.add(konvaImage);
      tr.moveToTop();
      selectNode(konvaImage);
      layer.batchDraw();

      if (window.babaDesk) {
        window.babaDesk.showToast(`Placed "${title}" on sandbox`, 'info');
      }
    };

    imageObj.onerror = function () {
      console.warn(`Could not load sticker image: ${svgOrImgUrl}`);
      if (window.babaDesk) {
        window.babaDesk.showToast(`Error loading sticker image`, 'error');
      }
    };

    if (svgOrImgUrl.startsWith('<svg')) {
      imageObj.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgOrImgUrl);
    } else {
      imageObj.src = svgOrImgUrl;
    }
  }

  function rotateSelected(degrees = 45) {
    if (!selectedNode) return;
    const currentRot = selectedNode.rotation();
    selectedNode.rotation((currentRot + degrees) % 360);
    layer.batchDraw();
  }

  function deleteSelected() {
    if (!selectedNode) return;
    const target = selectedNode;
    deselectNode();
    target.destroy();
    layer.batchDraw();
    if (window.babaDesk) {
      window.babaDesk.showToast('Sticker removed from sandbox', 'info');
    }
  }

  function bringForward() {
    if (!selectedNode) return;
    selectedNode.moveUp();
    tr.moveToTop();
    layer.batchDraw();
  }

  function sendBackward() {
    if (!selectedNode) return;
    selectedNode.moveDown();
    layer.batchDraw();
  }

  function clearSandbox() {
    if (!layer) return;
    deselectNode();
    const stickers = stage.find('.sticker-item');
    stickers.forEach(s => s.destroy());
    layer.batchDraw();
    if (window.babaDesk) {
      window.babaDesk.showToast('Sandbox canvas cleared', 'info');
    }
  }

  function exportSandboxPng() {
    if (!stage) return;
    deselectNode();
    const dataURL = stage.toDataURL({ pixelRatio: 2 });
    const link = document.createElement('a');
    link.download = `baba-sandbox-${Date.now()}.png`;
    link.href = dataURL;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    if (window.babaDesk) {
      window.babaDesk.showToast('Exported sandbox canvas as high-res PNG', 'success');
    }
  }

  // Expose to window
  window.babaSandbox = {
    init: initSandbox,
    addSticker: addStickerToCanvas,
    rotateSelected,
    deleteSelected,
    bringForward,
    sendBackward,
    clear: clearSandbox,
    exportPng: exportSandboxPng,
  };

  document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('sandbox-container')) {
      initSandbox();
    }
  });
})();
