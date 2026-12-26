"""Unit tests do not require ADB or a linked Google account."""
import unittest
from unittest.mock import patch
from xml.etree.ElementTree import Element
import viewer as v

class ViewerTests(unittest.TestCase):
    def test_verification_and_ads_stop_route(self):
        for state in ({'Sign in to confirm'}, {'Sponsored'}, {'Skip ad'}):
            with patch.object(v.g,'snapshot',return_value=state), self.assertRaises(v.StopRoute):
                v.inspect('test')
        with patch.object(v.g,'snapshot',return_value=set()), patch.object(v,'strings',return_value={'confirm you are not a bot'}), self.assertRaises(v.StopRoute):
            v.inspect('test')

    def test_disabled_and_outside_zone(self):
        n=Element('node',text='Explore',bounds='[0,50][100,110]',enabled='false')
        with patch.object(v.g,'screen',[n]):
            self.assertIsNone(v.control('Explore'))
            n.set('enabled','true')
            self.assertIsNone(v.control('Explore',lambda x,y:y>.7))
            self.assertIs(n,v.control('Explore'))
            self.assertIsNone(v.control('Exp'))

    @patch.object(v.g,'foreground',return_value=False)
    @patch.object(v.g,'sh')
    def test_no_interaction_outside_youtube(self,sh,focus):
        self.assertFalse(v.hit(Element('node',bounds='[0,0][20,20]')))
        sh.assert_not_called()

    @patch.object(v.g,'sh')
    @patch.object(v.g,'screen',[])
    def test_no_unfocused_query(self,sh):
        v.query('mars','test')
        sh.assert_not_called()

    @patch.object(v.g,'sh')
    @patch.object(v.g,'sample')
    @patch.object(v.g,'media',return_value=('ERROR',0,0))
    @patch.object(v,'route',return_value=set())
    def test_no_pause_if_playback_failed(self,route,media,sample,sh):
        v.player()
        sh.assert_not_called()

if __name__=='__main__':unittest.main()
