
document.addEventListener('DOMContentLoaded', function () {
    const copyButtons = document.querySelectorAll('[data-copy-target]');

    copyButtons.forEach(function (button) {
        button.addEventListener('click', async function () {
            const inputId = button.dataset.copyTarget;
            const input = document.getElementById(inputId);

            if (!input) return;

            try {
                await navigator.clipboard.writeText(input.value);
            } catch (error) {
                input.select();
                document.execCommand('copy');
                input.setSelectionRange(0, 0);
            }

            const originalText = button.textContent;
            button.textContent = 'Скопировано';

            setTimeout(function () {
                button.textContent = originalText;
            }, 1500);
        });
    });
});
