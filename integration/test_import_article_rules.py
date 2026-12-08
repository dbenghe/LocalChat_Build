"""Synthetic confirmed-class rules and import integration; no private data fixtures."""
import json,sys,tempfile,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),str(Path(__file__).resolve().parents[1]/'pdfcontrol')]
import mbs_artikelcatalogus as reader
import import_article_rules as rules
import import_audit as audit
import drawing_import as drawing

class RuleTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.file=Path(self.temp.name)/'rules.json'
  self.data={'schema_version':1,'factory':'alphen','entries':[{'id':'synthetic-approval','dimensions_mm':[13,27,45],'target':'Fixture opening class','code':'MBS999001','kind':'import_classification','evidence':{'approval':'Synthetic user-approved reference','rows':[2]}}]}
  self.cat=reader.Catalogus({'factory':'alphen','records':[{'code':'MBS999001','description':'Fixture opening class','category':'import','fields':{'eenheid':'st'}},{'code':'MBS999002','description':'Sparing rechthoek','category':'import','fields':{'eenheid':'st'}}]});self.cat.import_rules_path=self.file;self.save()
 def tearDown(self):self.temp.cleanup()
 def save(self):self.file.write_text(json.dumps(self.data),'utf-8')
 def test_exact_confirmed_class(self):
  result=rules.resolve('sparing13*27x45mm',self.cat);self.assertEqual(result['basisnaam'],'Fixture opening class');self.assertEqual(result['tekeninggegevens'],'13*27*45mm');self.assertFalse(result['import_classification']['physical_dimensions_changed'])
 def test_notation_only(self):
  for text in ['SPARING 13 x 27 x 45 mm','sparing13×27×45','sparing 13*27*45mm']:
   with self.subTest(text=text):self.assertEqual(rules.resolve(text,self.cat)['status'],'catalogus_uniek')
 def test_factory_isolated(self):
  for factory in ['soest','veenoord','lelystad','']:
   self.cat.data['factory']=factory;self.assertIsNone(rules.resolve('sparing13*27x45mm',self.cat))
 def test_no_nearest_size_depth_or_rotation(self):
  for text in ['sparing14*27x45mm','sparing13*27x46mm','sparing27*13x45mm','sparing13.1*27x45mm','sparing0*27x45mm']:
   with self.subTest(text=text):self.assertEqual(rules.resolve(text,self.cat)['status'],'importklasse_onbevestigd')
 def test_no_generic_fallback(self):
  found,codes=audit.canonical('sparing14*27x45mm',self.cat);self.assertEqual(codes,[]);self.assertNotEqual(found['basisnaam'],'Sparing rechthoek')
 def test_no_non_sparing_physical_substitution(self):
  for text in ['Anchor M12x70 GV','Isolatie PIR d=45','Comax 13x27x45','sparing rond Ø27']:
   self.assertIsNone(rules.resolve(text,self.cat))
 def test_extra_technical_qualifier_not_discarded(self):self.assertIsNone(rules.resolve('sparing13*27x45mm met sponning',self.cat))
 def test_missing_rules_fail_closed(self):self.file.unlink();self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def test_malformed_rules_fail_closed(self):self.file.write_text('{');self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def test_duplicate_rules_fail_closed(self):self.data['entries']*=2;self.save();self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def test_billing_target_rejected(self):self.data['entries'][0]['code']='MB999001';self.save();self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def test_changed_catalogue_rejected(self):self.data['entries'][0]['code']='MBS999003';self.save();self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def test_wrong_rule_factory_rejected(self):self.data['factory']='soest';self.save();self.assertEqual(rules.resolve('sparing13*27x45mm',self.cat)['status'],'importklasse_onbevestigd')
 def page(self,role='V'):
  return {'path':'fixture.pdf','page':1,'merk':'TEST','role':role,'fields':{'Aantal':'2','Lengte':'1000','Breedte':'500','Dikte':'45','Inhoud':'0.02'},'field_evidence':{},'method':'pdfcontrol_text_table','articles':[{'pos':'SP1','description':'sparing13*27x45mm','quantity':'3','bbox':None,'ocr_uncertain':False}]}
 def test_complete_record_preserves_dimensions_and_quantity(self):
  records,issues=drawing.make_records([self.page()],self.cat,'40');main,article=records;self.assertEqual(main['fields']['Status tekening'],'20');self.assertEqual(main['fields']['Fase'],'');self.assertEqual(article['fields']['Instortvoorziening'],'Fixture opening class');self.assertEqual(article['fields']['Lengte'],'45');self.assertEqual(article['fields']['Aantal'],'3');self.assertEqual(article['source']['original_description'],'sparing13*27x45mm');self.assertIn('import_classification',article['source']);self.assertNotIn('Status tekening',article['fields']);self.assertEqual(article['fields']['Tekenbureau'],'14337')
 def test_vw_does_not_duplicate_or_multiply(self):
  records,_=drawing.make_records([self.page(),self.page('W')],self.cat,'40');self.assertEqual(len(records),2);self.assertEqual(records[1]['fields']['Aantal'],'3')
 def test_no_unconfirmed_hoofdregel_or_mengsel(self):
  records,issues=drawing.make_records([self.page()],self.cat);self.assertIn('hoofdregel_required',[i['code']for i in issues]);self.assertNotIn('Mengsel',records[0]['fields'])
if __name__=='__main__':unittest.main()
