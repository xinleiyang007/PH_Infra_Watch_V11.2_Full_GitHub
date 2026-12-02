import unittest
from datetime import datetime,timezone
from email.utils import format_datetime
from scripts.collect import categories,parse,merge
class Test(unittest.TestCase):
 def test_categories(self):self.assertEqual(categories('rooftop solar'),['solar_rooftop'])
 def test_ict(self):self.assertIn('elv_fiber',categories('structured cabling'))
 def test_feed(self):
  b=f'<rss><channel><item><title>Philippines solar farm tender</title><link>https://example.org/a</link><pubDate>{format_datetime(datetime.now(timezone.utc))}</pubDate></item></channel></rss>'.encode();s={'id':'test','publisher':'test','label':'Test','method':'rss'};r,n=parse(b,s);self.assertEqual(n,1);self.assertEqual(len(r),1);self.assertFalse(r[0]['verified']);self.assertEqual(r[0]['extracted_facts']['fields'],{});self.assertEqual(len(merge(r,r)),1)
 def test_preserve(self):
  x={'id':'a','title':'solar','publisher':'test','url':'https://example.org/a','title_zh':'原有翻译'};y={**x,'id':'b','title_zh':''};self.assertEqual(merge([x],[y]),[x])
 def test_bad_date(self):self.assertEqual(parse(b'<rss><channel><item><title>Philippines solar</title></item></channel></rss>',{'id':'test','publisher':'test'})[0],[])
