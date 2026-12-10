//  Password show/hide (login page)
const pwToggle = document.getElementById('pwToggle');
if (pwToggle) {
  pwToggle.addEventListener('click', () => {
    const pw = document.getElementById('password');
    const show = pw.type === 'password';
    pw.type = show ? 'text' : 'password';
    pwToggle.textContent = show ? '🙈' : '👁';
  });
}

// Upload preview + loading state (main page)
const fileInput   = document.getElementById('fileInput');
const dropZone    = document.getElementById('dropZone');
const previewImg  = document.getElementById('preview');
const previewWrap = document.getElementById('preview-wrap');
const fileName    = document.getElementById('file-name');
const uploadForm  = document.getElementById('uploadForm');

function showPreview() {
  const file = fileInput.files[0];
  if (!file) return;
  previewImg.src = URL.createObjectURL(file);
  fileName.textContent = file.name;
  previewWrap.style.display = 'block';
}

if (fileInput) {
  fileInput.addEventListener('change', showPreview);

  dropZone.addEventListener('dragover', e => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
  });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    if (e.dataTransfer.files[0]) {
      fileInput.files = e.dataTransfer.files;
      showPreview();
    }
  });

  uploadForm.addEventListener('submit', () => {
    const btn = document.getElementById('submitBtn');
    document.getElementById('btnText').textContent = 'Analysing…';
    btn.insertAdjacentHTML('afterbegin', '<span class="spinner"></span>');
    // disable after the browser has captured the form data
    setTimeout(() => { btn.disabled = true; }, 0);
  });

  // Scroll to the result after a prediction
  const result = document.getElementById('result');
  if (result) result.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Confidence bar width (kept out of the HTML so editors don't flag Jinja in style="")
document.querySelectorAll('.bar-fill[data-width]').forEach(el => {
  el.style.width = el.dataset.width + '%';
});