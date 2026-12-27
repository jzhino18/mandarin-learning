// Adds a "See it in a sentence" button under the word on the hsk-exam.com quiz.
// The Chinese sentence and pinyin show straight away; the English stays blurred
// until you answer (or tap it), so it gives you context without giving away the answer.
(function () {
  'use strict';

  var SENTENCES = window.HSK_CONTEXT || {};
  var OPEN_KEY = 'hskContextOpen';

  var zhEl = document.getElementById('quiz-zh');
  var pinyinEl = document.getElementById('quiz-pinyin');
  var feedbackEl = document.getElementById('quiz-feedback');
  if (!zhEl || !pinyinEl) return;

  // ---- Build the button and panel ----
  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'ctx-btn';
  btn.setAttribute('aria-expanded', 'false');

  var panel = document.createElement('div');
  panel.className = 'ctx-panel';
  panel.hidden = true;

  var zhLine = document.createElement('div');
  zhLine.className = 'ctx-zh';
  var zhText = document.createElement('span');
  var speakBtn = document.createElement('button');
  speakBtn.type = 'button';
  speakBtn.className = 'ctx-speak';
  speakBtn.textContent = '🔊';
  speakBtn.title = 'Play the sentence';
  speakBtn.setAttribute('aria-label', 'Play the sentence');
  zhLine.appendChild(zhText);
  zhLine.appendChild(speakBtn);

  var pyLine = document.createElement('div');
  pyLine.className = 'ctx-py';

  var enLine = document.createElement('button');
  enLine.type = 'button';
  enLine.className = 'ctx-en';
  enLine.title = 'Tap to show the translation';

  panel.appendChild(zhLine);
  panel.appendChild(pyLine);
  panel.appendChild(enLine);

  pinyinEl.insertAdjacentElement('afterend', btn);
  btn.insertAdjacentElement('afterend', panel);

  // ---- State ----
  var current = null; // the sentence entry for the word on screen
  var isOpen = localStorage.getItem(OPEN_KEY) === '1';

  function setOpen(open) {
    isOpen = open;
    localStorage.setItem(OPEN_KEY, open ? '1' : '0');
    render();
  }

  function setTranslationHidden(hidden) {
    enLine.classList.toggle('ctx-blur', hidden);
    enLine.disabled = !hidden;
  }

  function render() {
    var word = (zhEl.textContent || '').trim();
    var visible = zhEl.style.display !== 'none'; // hidden on grammar quizzes
    current = visible ? SENTENCES[word] : null;

    btn.hidden = !current;
    if (!current) { panel.hidden = true; return; }

    btn.textContent = isOpen ? '💬 Hide sentence' : '💬 See it in a sentence';
    btn.setAttribute('aria-expanded', String(isOpen));
    panel.hidden = !isOpen;

    // Sentence with the quiz word highlighted
    var zh = current[0];
    var at = zh.indexOf(word);
    zhText.textContent = '';
    if (at === -1) {
      zhText.textContent = zh;
    } else {
      zhText.appendChild(document.createTextNode(zh.slice(0, at)));
      var mark = document.createElement('mark');
      mark.textContent = word;
      zhText.appendChild(mark);
      zhText.appendChild(document.createTextNode(zh.slice(at + word.length)));
    }
    pyLine.textContent = current[1];
    enLine.textContent = current[2];
  }

  function answered() {
    return feedbackEl && feedbackEl.style.display === 'block';
  }

  // ---- Speech (same Web Speech API the site's own 🔊 uses) ----
  function zhVoice() {
    var voices = window.speechSynthesis ? speechSynthesis.getVoices() : [];
    var zh = voices.filter(function (v) { return /^zh[-_](cn|hans)/i.test(v.lang); });
    if (!zh.length) zh = voices.filter(function (v) { return /^zh/i.test(v.lang); });
    var preferred = zh.filter(function (v) { return /tingting|google/i.test(v.name); });
    return preferred[0] || zh[0] || null;
  }

  function speak(text) {
    if (!window.speechSynthesis) return;
    speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text);
    var v = zhVoice();
    if (v) u.voice = v;
    u.lang = v ? v.lang : 'zh-CN';
    u.rate = 0.85;
    speechSynthesis.speak(u);
  }

  // ---- Events ----
  btn.addEventListener('click', function () { setOpen(!isOpen); });
  speakBtn.addEventListener('click', function () { if (current) speak(current[0]); });
  enLine.addEventListener('click', function () { setTranslationHidden(false); });

  // New question: the site rewrites #quiz-zh. Re-render and blur the translation again.
  new MutationObserver(function () {
    render();
    setTranslationHidden(!answered());
  }).observe(zhEl, { childList: true, characterData: true, subtree: true, attributes: true });

  // Answered: the site shows #quiz-feedback. Reveal the translation.
  if (feedbackEl) {
    new MutationObserver(function () {
      if (answered()) setTranslationHidden(false);
    }).observe(feedbackEl, { attributes: true, attributeFilter: ['style', 'class'] });
  }

  render();
  setTranslationHidden(!answered());
})();
