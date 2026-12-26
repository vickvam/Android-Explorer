import unittest
from xml.etree.ElementTree import fromstring
from explore import inspect

class Navigation(unittest.TestCase):
    def node(self, text, extra=''):
        root = fromstring(f'<node text="{text}" class="android.widget.Button" enabled="true" clickable="true" bounds="[0,0][100,400]" package="demo" {extra}/>')
        return inspect(root,'demo')

    def test_menu(self):
        self.assertEqual(self.node('Menu')[1], [('Menu','tap',50,200)])

    def test_skip(self):
        for name in ('Hapus','Bayar','Login','Kirim','Detail pembayaran',''):
            self.assertFalse(self.node(name)[1])

    def test_password(self):
        self.assertEqual(self.node('Menu','password="true"'), ([],[]))

    def test_scroll(self):
        self.assertEqual(self.node('','scrollable="true"')[1][0][1],'swipe')

    def test_foreign(self):
        self.assertEqual(inspect(fromstring('<node package="other" text="Menu"/>'),'demo'),([],[]))
