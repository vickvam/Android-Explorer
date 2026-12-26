import unittest
from unittest.mock import patch
from xml.etree.ElementTree import Element
import remaining as r
g=r.g

class GuestFilters(unittest.TestCase):
    def setUp(self):
        g.w,g.h=1080,1920
        g.screen=[Element('node',text='Duration',bounds='[100,400][260,500]'),
                  Element('node',bounds='[400,395][920,505]',enabled='true',clickable='true'),
                  Element('node',bounds='[500,695][990,805]',enabled='true',clickable='true')]

    def test_target_same_row(self):
        self.assertEqual(r.row_target('Duration'),(660,450))
        self.assertIsNone(r.row_target('Upload date'))

    @patch.object(g,'sh')
    @patch.object(g,'foreground',return_value=False)
    def test_foreign_focus(self,fg,sh):
        self.assertEqual(r.filter_choice('Duration',['Under 4 minutes']),(set(),False))
        sh.assert_not_called()

    @patch.object(r,'read',return_value={'Apply'})
    @patch.object(g,'foreground',return_value=True)
    @patch.object(g,'sh')
    def test_no_choice(self,sh,fg,read):
        self.assertFalse(r.filter_choice('Duration',['Under 4 minutes'])[1])
        sh.assert_called_once_with('input','tap',660,450)

    @patch.object(g,'foreground',return_value=True)
    @patch.object(g,'sh')
    def test_confirmation(self,sh,fg):
        def menu(tag):
            g.screen=[Element('node',text='Over 20 minutes',bounds='[300,150][660,210]')]
            return {'Apply'} if tag.endswith('selected') else {'Over 20 minutes'}
        with patch.object(r,'read',side_effect=menu):
            self.assertTrue(r.filter_choice('Duration',['Over 20 minutes'])[1])
        self.assertEqual(sh.call_count,2)

if __name__=='__main__':unittest.main()
