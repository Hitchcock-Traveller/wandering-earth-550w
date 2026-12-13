const RENDERS = [
  ['/renders/01_550W_4K_Hero_Studio.png', '550W 工作室主视图'],
  ['/renders/02_550W_4K_Macro_MOSS_Optics.png', 'MOSS 光学组件特写'],
  ['/renders/03_550W_4K_Rear_Core_Engineering.png', '550W 后部核心结构'],
];

export function initGallery() {
  const open = document.querySelector('#gallery-open');
  const gallery = document.querySelector('#gallery');
  const close = document.querySelector('#gallery-close');
  if (!open || !gallery || !close) return;

  if (!gallery.querySelector('img')) {
    const grid = document.createElement('div');
    grid.className = 'gallery-grid';
    for (const [src, alt] of RENDERS) {
      const image = document.createElement('img');
      image.src = src;
      image.alt = alt;
      image.loading = 'lazy';
      grid.append(image);
    }
    gallery.append(grid);
  }

  if (!gallery.querySelector('video')) {
    const video = document.createElement('video');
    video.src = '/renders/550W_MOSS_Cycles_Turntable_1080p.mp4';
    video.controls = true;
    video.loop = true;
    video.muted = true;
    video.playsInline = true;
    video.preload = 'metadata';
    video.setAttribute('aria-label', '550W MOSS Cycles 旋转展示');
    gallery.append(video);
  }

  const setOpen = (value) => {
    gallery.hidden = !value;
    gallery.setAttribute('aria-hidden', String(!value));
    open.setAttribute('aria-expanded', String(value));
    if (value) close.focus();
    else open.focus();
  };

  open.addEventListener('click', () => setOpen(true));
  close.addEventListener('click', () => setOpen(false));
  gallery.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') setOpen(false);
  });
  setOpen(false);
}
