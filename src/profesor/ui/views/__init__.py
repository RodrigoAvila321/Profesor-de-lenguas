from .home import HomeView
from .listening import ListeningView
from .placement import PlacementView
from .reading import ReadingView
from .settings import SettingsView
from .speaking import SpeakingView
from .vocabulary import VocabularyView
from .writing import WritingView

VIEW_CLASSES = {
    "home": HomeView,
    "placement": PlacementView,
    "reading": ReadingView,
    "listening": ListeningView,
    "speaking": SpeakingView,
    "writing": WritingView,
    "vocabulary": VocabularyView,
    "settings": SettingsView,
}
