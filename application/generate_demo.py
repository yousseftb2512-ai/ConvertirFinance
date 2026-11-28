from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
import pypdfium2 as pdfium

root=Path(__file__).resolve().parent/'exemples';root.mkdir(exist_ok=True)
p=root/'releve_fictif.pdf';c=canvas.Canvas(str(p),pagesize=A4)
c.setFillColor(HexColor('#17324d'));c.rect(0,755,595,87,fill=1,stroke=0);c.setFillColor(HexColor('#ffffff'));c.setFont('Helvetica-Bold',20);c.drawString(40,800,'BANQUE DEMO — RELEVE FICTIF');c.setFont('Helvetica',11);c.drawString(40,779,'Document pour test uniquement — aucune donnée réelle')
c.setFillColor(HexColor('#17324d'));c.setFont('Helvetica',12);c.drawString(40,720,'Période du 01/11/2026 au 30/11/2026');c.drawString(40,690,'Solde précédent créditeur : + 1 250,00 EUR')
c.setFillColor(HexColor('#e6edf2'));c.rect(34,633,527,29,fill=1,stroke=0);c.setFillColor(HexColor('#17324d'));c.setFont('Helvetica-Bold',10)
for x,t in [(40,'Date'),(117,'Date valeur'),(201,'Libellé opération'),(426,'Débit'),(510,'Crédit')]:c.drawString(x,644,t)
rows=[('02/11/2026','02/11/2026','VIREMENT SALAIRE','', '2 850,00'),('03/11/2026','03/11/2026','CB SUPERMARCHE','85,20',''),('04/11/2026','04/11/2026','PRELEVEMENT ENERGIE','65,00',''),('05/11/2026','05/11/2026','ASSURANCE AUTO','48,90',''),('06/11/2026','06/11/2026','VIREMENT RECU','','150,00'),('08/11/2026','08/11/2026','RETRAIT DAB','100,00',''),('12/11/2026','12/11/2026','CB TRANSPORT','24,50',''),('18/11/2026','18/11/2026','VIREMENT LOYER','780,00','')]
c.setFont('Helvetica',10)
for i,(d,v,l,de,cr) in enumerate(rows):
 y=609-i*28;c.setFillColor(HexColor('#17324d'));c.drawString(40,y,d);c.drawString(117,y,v);c.drawString(201,y,l);c.drawRightString(453,y,de);c.drawRightString(542,y,cr);c.setStrokeColor(HexColor('#dfe7ed'));c.line(35,y-10,560,y-10)
c.setFont('Helvetica-Bold',12);c.drawString(40,350,'Nouveau solde créditeur : + 3 146,40 EUR');c.setFont('Helvetica',9);c.drawString(40,60,'EXEMPLE FICTIF - NON UTILISABLE COMME JUSTIFICATIF');c.save()
with pdfium.PdfDocument(str(p)) as doc:
    page=doc[0]; bitmap=page.render(scale=3)
    try: bitmap.to_pil().save(root/'releve_fictif_scan.png')
    finally: bitmap.close(); page.close()
scan=canvas.Canvas(str(root/'releve_fictif_scan.pdf'),pagesize=A4)
scan.drawImage(str(root/'releve_fictif_scan.png'),0,0,width=A4[0],height=A4[1]);scan.save()
