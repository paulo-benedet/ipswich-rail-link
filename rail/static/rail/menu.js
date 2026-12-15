const menuButton = document.querySelector('.menu-button');
const mainNav = document.querySelector('#main-nav');

document.body.classList.add('js-enabled');

menuButton.addEventListener('click', function () {
    const isOpen = mainNav.classList.toggle('is-open');
    menuButton.setAttribute('aria-expanded', isOpen);
});
