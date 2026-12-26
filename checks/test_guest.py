import unittest
from unittest.mock import patch
from xml.etree.ElementTree import Element
from checks import guest

class ReadOnlyTests(unittest.TestCase):
    def test_labels(self):
        self.assertTrue(guest.matches("Shorts","Shorts, tab, 2 of 5"))
        self.assertTrue(guest.matches("Comments","Comments 12K"))
        self.assertFalse(guest.matches("Comments","Add a comment"))
        self.assertFalse(guest.matches("Search","Search with your voice"))

    def test_ignored(self):
        for name in ("Subscribe","Like","Share","Sign in","Buy","Post","Delete"):
            self.assertFalse(guest.tap(name))

    def test_bounds(self):
        self.assertIsNone(guest.point(Element("node",bounds="[-10,2][50,25]")))
        self.assertIsNone(guest.point(Element("node",bounds="")))
        self.assertEqual(guest.point(Element("node",bounds="[0,30][100,70]")),(50,50))

    @patch.object(guest,'sh')
    def test_media(self,sh):
        sh.return_value="state=PlaybackState {state=PLAYING(3), position=3850, buffered position=6030, speed=1.0}"
        self.assertEqual(guest.media(),("PLAYING",3850,"1.0"))
        sh.return_value=""
        self.assertEqual(guest.media(),("none",-1,"?"))

    @patch.object(guest,'foreground',return_value=False)
    @patch.object(guest,'screen',[Element('node',text='Search',enabled='true',bounds='[10,30][20,60]')])
    @patch.object(guest,'sh')
    def test_external(self,sh,_):
        self.assertFalse(guest.tap('Search'))
        sh.assert_not_called()

class WindowTests(unittest.TestCase):
    @patch.object(guest,'screen',[Element('node',package=guest.APP)])
    @patch.object(guest,'sh')
    def test_popup(self,sh):
        sh.side_effect=['mCurrentFocus=Window{abc PopupWindow:987}', 'topResumedActivity=ActivityRecord{a u0 '+guest.APP+'/Home}']
        self.assertTrue(guest.foreground())
        sh.side_effect=['mCurrentFocus=Window{abc PopupWindow:987}', 'topResumedActivity=ActivityRecord{a u0 unrelated/App}']
        self.assertFalse(guest.foreground())

    @patch.object(guest,'sh',return_value='mCurrentFocus=Window{abc u0 android/Other}')
    def test_elsewhere(self,sh):
        self.assertFalse(guest.foreground())
