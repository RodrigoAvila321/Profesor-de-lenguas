from .home import HomeView
from .language import LanguageView
from .listening import ListeningView
from .placement import PlacementView
from .reading import ReadingView
from .settings import SettingsView
from .speaking import SpeakingView
from .vocabulary import VocabularyView
from .writing import WritingView
from .zh_chars import ZhCharsView
from .zh_home import ZhHomeView
from .zh_pinyin import ZhPinyinView
from .zh_radicals import ZhRadicalsView
from .zh_review import ZhReviewView
from .zh_strokes import ZhStrokesView
from .zh_words import ZhWordsView

VIEW_CLASSES = {
    "home": HomeView,
    "placement": PlacementView,
    "reading": ReadingView,
    "listening": ListeningView,
    "speaking": SpeakingView,
    "writing": WritingView,
    "vocabulary": VocabularyView,
    "settings": SettingsView,
    "language": LanguageView,
    "zh_home": ZhHomeView,
    "zh_pinyin": ZhPinyinView,
    "zh_strokes": ZhStrokesView,
    "zh_radicals": ZhRadicalsView,
    "zh_chars": ZhCharsView,
    "zh_words": ZhWordsView,
    "zh_review": ZhReviewView,
}
