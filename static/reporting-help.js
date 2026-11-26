const helpForm = document.getElementById('reporting-help-form');
const helpAnswer = document.getElementById('reporting-answer');

helpForm.addEventListener('submit', async event => {
  event.preventDefault();
  const button = helpForm.querySelector('button');
  const body = new FormData(helpForm);
  button.disabled = true;
  helpAnswer.textContent = helpForm.dataset.wait;
  try {
    const response = await fetch(helpForm.action, {method: 'POST', body});
    const result = await response.json();
    helpAnswer.textContent = result.answer || helpForm.dataset.error;
  } catch {
    helpAnswer.textContent = helpForm.dataset.error;
  } finally {
    button.disabled = false;
  }
});
