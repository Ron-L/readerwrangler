// sendToComputer.js — "Send this page to my computer" (outside review 4 item 3; Ron, 2026-12-01). ONE implementation for
// the landing page and the phone view: any element marked data-send-to-computer sends the site's front page — the phone's
// own share sheet (email, messages, notes…) where the browser has one, else its mail app with the link filled in,
// addressed to nobody. We send nothing and learn no address.
(function () {
    function sendToComputer() {
        var url = new URL('./', location.href).href;        // the site's front page, wherever this copy lives
        var text = 'Set up ReaderWrangler on my computer';
        var mail = function () {
            location.href = 'mailto:?subject=' + encodeURIComponent('ReaderWrangler — set up on my computer')
                + '&body=' + encodeURIComponent(text + ': ' + url);
        };
        if (navigator.share) {
            navigator.share({ title: 'ReaderWrangler', text: text, url: url })
                .catch(function (err) { if (!err || err.name !== 'AbortError') mail(); });   // cancelled: nothing to do
        } else {
            mail();
        }
    }
    document.addEventListener('click', function (e) {
        if (e.target.closest && e.target.closest('[data-send-to-computer]')) sendToComputer();
    });
})();
