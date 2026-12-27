# HSK Quiz Context Sentences

A Chrome extension that adds a **💬 See it in a sentence** button to the vocabulary quiz on hsk-exam.com.

Click it and you get a Gen Z example sentence for the word on screen: the Chinese with the word highlighted, the pinyin, and a 🔊 button that reads the sentence aloud. The English translation stays blurred until you answer, so it gives you a hint without giving the answer away. Tap the blur if you want it early. If you leave the panel open, it stays open for the next question.

Sentences cover all 300 HSK 1 words. On other levels the button doesn't appear yet.

## Install

1. Open `chrome://extensions` (works in Chrome, Arc, Edge and Brave).
2. Turn on **Developer mode** (top right).
3. Click **Load unpacked** and pick this `hsk-context-sentences` folder.
4. Open https://hsk-exam.com/quiz?level=hsk1&type=hundred and start the quiz.

After editing any file, click the reload icon on the extension's card and refresh the quiz tab.

## Files

- `sentences.js`: the sentences, keyed by word: `"词": [Chinese, pinyin, English]`. Add HSK 2 words here the same way.
- `content.js`: adds the button and panel, and watches the quiz for new questions and answers.
- `content.css`: styling, using the site's own colors.
