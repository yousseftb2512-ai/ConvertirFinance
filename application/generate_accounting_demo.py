from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
import pypdfium2 as pdfium
root=Path(__file__).parent/'exemples'
examples={
'bilan': [('Actif',['Brut','Amortissements','Net','N-1'], [('Immobilisations','100 000','20 000','80 000','75 000'),('Créances','30 000','','30 000','25 000'),('Disponibilités','20 000','','20 000','15 000'),('Total actif','150 000','20 000','130 000','115 000')]),('Passif',['2026','2025'],[('Capitaux propres','75 000','65 000'),('Dettes','55 000','50 000'),('Total passif','130 000','115 000')])],
'resultat':[('', ['2026','2025'],[('Chiffre d’affaires','240 000','210 000'),('Autres produits','10 000','5 000'),('Total produits','250 000','215 000'),('Achats','100 000','90 000'),('Charges de personnel','90 000','80 000'),('Autres charges','35 000','30 000'),('Total charges','225 000','200 000'),('Résultat net','25 000','15 000')])],
'tresorerie':[('', ['2026','2025'],[('Trésorerie initiale','15 000','12 000'),('Flux opérationnels','35 000','25 000'),('Flux d’investissement','(20 000)','-15 000'),('Flux de financement','-10 000','-7 000'),('Variation de trésorerie','5 000','3 000'),('Trésorerie finale','20 000','15 000')])]}
for kind,sections in examples.items():
 c=canvas.Canvas(str(root/f'{kind}_fictif.pdf'),pagesize=A4);c.setFillColor(HexColor('#123047'));c.setFont('Helvetica-Bold',19);c.drawString(35,800,{'bilan':'BILAN COMPTABLE','resultat':'COMPTE DE RESULTAT','tresorerie':'TABLEAU DE FLUX DE TRESORERIE'}[kind]);c.setFont('Helvetica',11);c.drawString(35,775,'Société fictive · Exercices 2026 et 2025 · Montants en EUR');y=730
 for sec,headers,rows in sections:
  if sec:c.setFont('Helvetica-Bold',14);c.drawString(35,y,sec);y-=28
  xs=[285,375,465,550] if len(headers)==4 else [445,550];c.setFont('Helvetica-Bold',9);c.drawString(35,y,'Poste');
  for x,h in zip(xs,headers):c.drawCentredString(x,y,h)
  y-=27;c.setFont('Helvetica',10)
  for r in rows:
   c.drawString(35,y,r[0])
   for x,v in zip(xs,r[1:]):c.drawCentredString(x,y,v)
   y-=25
  y-=25
 c.setFont('Helvetica',9);c.drawString(35,55,'EXEMPLE FICTIF — NE PAS UTILISER COMME JUSTIFICATIF');c.save()
with pdfium.PdfDocument(str(root/'resultat_fictif.pdf')) as d:
 p=d[0];b=p.render(scale=3);b.to_pil().save(root/'resultat_fictif_scan.png');b.close();p.close()
