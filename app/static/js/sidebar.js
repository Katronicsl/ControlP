
document.addEventListener('DOMContentLoaded', function () {
    const toggleButton = document.getElementById('sidebarToggle');
    const pageBody = document.querySelector('.admin-body, .operator-body');

    if (!toggleButton || !pageBody) {
        return;
    }

    toggleButton.addEventListener('click', function () {
        const isHidden = pageBody.classList.toggle('sidebar-hidden');

        toggleButton.setAttribute(
            'aria-expanded',
            String(!isHidden)
        );

        toggleButton.setAttribute(
            'aria-label',
            isHidden ? 'Показать меню' : 'Скрыть меню'
        );
    });
});
