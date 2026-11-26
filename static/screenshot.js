const form = document.querySelector('.ocr');
const input = document.querySelector('#image');
const preview = document.querySelector('#screenshot-preview');
const remove = document.querySelector('#remove-image');
const scan = document.querySelector('#scan-image');
const status = document.querySelector('#ocr-status');
let previewUrl;

function updatePreview() {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  const file = input.files[0];
  previewUrl = file ? URL.createObjectURL(file) : undefined;
  if (previewUrl) preview.src = previewUrl;
  else preview.removeAttribute('src');
  preview.hidden = remove.hidden = !previewUrl;
}
input.addEventListener('change', updatePreview);
remove.addEventListener('click', () => {
  input.value = '';
  updatePreview();
  input.focus();
});
form.addEventListener('submit', () => {
  scan.disabled = true;
  status.textContent = form.dataset.reading;
});
window.addEventListener('pageshow', () => {
  scan.disabled = false;
  status.textContent = '';
  updatePreview();
});
