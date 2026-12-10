// sendToComputer.js — "Send this link to my computer" (outside review 4 item 3; Ron, 2026-12-01). ONE implementation for
// the landing page and the phone view: any element marked data-send-to-computer sends the site's front page — the phone's
// own share sheet (email, messages, notes…) where the browser has one, else its mail app with the link filled in,
// addressed to nobody. We send nothing and learn no address.

// The button's words, in ONE place (7.36.0-alpha.4; Ron, 2026-12-10, Q-063 — these words everywhere; GLOSSARY.md): the
// phone view's buttons show SEND_TO_COMPUTER_WORDS; a page's own button (the landing page's — this script loads after
// it) is written empty and gets them here. (Were three: "Send this page…", "Send this link…" and the demo strip's
// "Send this to my computer".)
var SEND_TO_COMPUTER_WORDS = 'Send this link to my computer';
(function () {
    var buttons = document.querySelectorAll('[data-send-to-computer]');
    for (var i = 0; i < buttons.length; i++) {
        if (!buttons[i].textContent.trim()) buttons[i].textContent = SEND_TO_COMPUTER_WORDS;
    }
})();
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
