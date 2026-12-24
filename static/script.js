// Small client-side helper: confirm before leaving the app through logout.
document.addEventListener("DOMContentLoaded", function () {
    const logoutLink = document.querySelector('a[href$="/logout"]');
    if (logoutLink) {
        logoutLink.addEventListener("click", function (event) {
            if (!window.confirm("Are you sure you want to log out?")) {
                event.preventDefault();
            }
        });
    }
});
