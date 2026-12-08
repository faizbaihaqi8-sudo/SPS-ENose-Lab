from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pandas as pd
p=Path(__file__).parent;o=p/'output';d=Document();s=d.sections[0];s.page_width=Inches(8.27);s.page_height=Inches(11.69);s.top_margin=s.bottom_margin=Inches(.7);s.left_margin=s.right_margin=Inches(.8)
normal=d.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(11);normal.paragraph_format.space_after=Pt(5);normal.paragraph_format.line_spacing=1.08
for n in ['Heading 1','Heading 2']:
 st=d.styles[n];st.font.name='Times New Roman';st.font.color.rgb=RGBColor.from_string('203E59');st.font.size=Pt(14 if n=='Heading 1' else 12);st.paragraph_format.space_before=Pt(8);st.paragraph_format.space_after=Pt(4)
h=s.header.paragraphs[0];h.text='SISTEM PENGOLAHAN SINYAL  |  E-NOSE LAB';h.runs[0].font.size=Pt(9);h.runs[0].font.color.rgb=RGBColor.from_string('526578')
f=s.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.RIGHT;f.add_run('Tahap 08  •  ');field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
def para(t):return d.add_paragraph(t)
def head(t):d.add_heading(t,level=1)
def img(n,cap,w=5.9):
 q=para('');q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.add_run().add_picture(str(o/'figures'/n),width=Inches(w));q.paragraph_format.space_after=Pt(1)
 q=para(cap);q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.runs[0].italic=True;q.runs[0].font.size=Pt(9)
def table(headers,rows):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid'
 for c,v in zip(t.rows[0].cells,headers):c.text=str(v)
 for row in rows:
  for c,v in zip(t.add_row().cells,row):c.text=str(v)
 for i,row in enumerate(t.rows):
  for cell in row.cells:
   if i==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DDE7EF');cell._tc.get_or_add_tcPr().append(sh)
   for q in cell.paragraphs:
    q.paragraph_format.space_after=Pt(2);q.paragraph_format.space_before=Pt(2)
    for run in q.runs:run.font.size=Pt(10);run.bold=(i==0)
m=pd.read_csv(o/'metrics.csv');q=para('LAPORAN TEKNIS • TAHAP 08');q.runs[0].bold=True
q=para('Ekstraksi Fitur dan Validasi Model E-Nose');q.runs[0].bold=True;q.runs[0].font.size=Pt(21);q.runs[0].font.color.rgb=RGBColor.from_string('203E59')
head('1. Tujuan dan dasar teori')
para('Tahap ini menghubungkan pemrosesan sinyal dengan pengambilan keputusan melalui fitur waktu, deskriptor Fourier, PCA, klasifikasi k-NN dan LDA, serta regresi Ridge. Acuan utama ialah Modul SPS Lanjut E-Nose Bab 5–7. Seluruh 1.682 rekaman standar Tahap 2 diperiksa. Evaluasi membandingkan fitur dari sinyal mentah dan prapemrosesan dengan model dan lipatan yang sama; hasil bukan optimasi model akhir.')
para('Lima fitur waktu per kanal: rerata x, maksimum dan minimum perubahan v = x − b, integral trapesium v terhadap indeks sampel, serta maksimum beda-sampel. b ialah rerata 10% sampel awal, bukan baseline udara bersih yang terverifikasi. Savitzky–Golay orde 2 digunakan per unit dengan jendela 5–21 sesuai dataset. Fitur DFT ialah magnitudo |X[k]|/N pada K bin nonnegatif pertama dari sinyal terkoreksi baseline, tanpa penggandaan amplitudo. K = 16 untuk Pork dan 32 untuk Mixed Explosives.')
para('Normalisasi z-score dan imputasi median hanya dipasang pada data pelatihan dalam pipeline setiap lipatan. k-NN menggunakan k = 5 (atau jumlah latih bila lebih kecil); LDA menggunakan shrinkage otomatis. Ridge dua keluaran menggunakan alpha = 1. PCA pada seluruh data digunakan hanya untuk visualisasi deskriptif, tidak sebagai masukan model validasi. Akurasi dihitung dari semua prediksi uji; simpangan baku akurasi lipatan bukan interval kepercayaan.')
head('2. Unit analisis dan skema validasi')
table(['Dataset','Unit fitur','Validasi'],[('Beef','888 blok × 30 sampel','12 leave-one-cut-out'),('Pork','420 rekaman','5-fold berstrata'),('Mixed Explosives','420 rekaman augmented','5-fold eksploratif'),('Staircase','99 rekaman','5-fold berstrata'),('Calibration','418 rekaman valid','164 Desember; lintas-batch 149→140'),('Fruit','673 objek-hari dari 68 objek','5-fold GroupKFold objek'),('NH₃/H₂','35 kondisi','Leave-one-mixture-out'),('Polymer','47 blok kandidat','PCA saja; label belum pasti')])
para('Pork, Mixed Explosives dan Staircase tidak memiliki grup sumber independen terverifikasi. Khusus Mixed, kemungkinan kerabat augmentasi tersebar di lipatan, sehingga angka tidak mengukur generalisasi independen. Untuk Fruit, agregasi satu tanggal UTC tidak menjamin sensor diukur bersamaan. Semua keputusan parameter didokumentasikan dalam README.')
d.add_page_break();head('3. Hasil klasifikasi dan evaluasi prapemrosesan')
rows=[]
for k,label in [('beef','Beef'),('pork','Pork'),('mixed_explosives','Mixed*'),('staircase','Staircase'),('fruit','Fruit'),('calibration_dec','Cal. Desember'),('calibration_cross_batch','Cal. lintas-batch'),('pork_dft','Pork DFT'),('mixed_explosives_dft','Mixed DFT*')]:
 for model in ['knn','lda']:
  t=m[(m.dataset==k)&(m.model==model)].set_index('variant')
  if len(t):rows.append([label,model.upper(),f'{100*t.loc["raw","accuracy"]:.2f}',f'{100*t.loc["filtered","accuracy"]:.2f}',f'{100*(t.loc["filtered","accuracy"]-t.loc["raw","accuracy"]):+.2f}'])
table(['Dataset','Model','Raw (%)','Proses (%)','Δ poin'],rows)
para('*Mixed augmented: hasil internal eksploratif. Akurasi antardataset tidak dapat langsung dirangking karena unit dan skema validasi berbeda. Pada Fruit, “proses” berarti agregasi median per sensor-hari, sedangkan raw berarti rerata. Pada dataset lain digunakan SG. Tidak dilakukan tuning hyperparameter berdasarkan hasil uji.')
img('comparison_knn.png','Gambar 1. Akurasi k-NN sebelum dan sesudah prapemrosesan, berdasarkan skema validasi masing-masing.',6.4)
para('Filtering tidak menjamin peningkatan akurasi. Beef k-NN meningkat 3,15 poin, tetapi LDA menurun 0,23 poin. Fruit k-NN meningkat 2,97 poin. Pada Pork, fitur waktu lebih informatif daripada deskriptor DFT yang dipilih. Angka tidak harus sama dengan tabel modul karena definisi fitur, jendela, pemilihan data dan model berbeda.')
d.add_page_break();head('4. Regresi campuran dan pengaruh batch')
table(['Target','Raw R²','SG R²','Raw RMSE','SG RMSE'],[[k,*(f'{m[(m.model=="ridge_"+k)&(m.variant==v)].iloc[0][metric]:.4f}' for metric in ['r2','rmse'] for v in ['raw','filtered'])] for k in ['Gas_A','Gas_B']])
para('Regresi memakai log1p puncak absolut dan integral indeks masing-masing 10 kanal, dengan SG 21 sampel pada varian filtered. Satuan konsentrasi asli tidak terdokumentasi; RMSE dilaporkan dalam satuan file, bukan ppm. Setiap kondisi hanya diuji setelah dikeluarkan dari data latih.')
img('nh3_regression.png','Gambar 2. Prediksi Ridge vs target asli untuk 35 kondisi (LOO).',6.2)
para('Calibration: hanya segmen terpanjang dengan interval tepat 1 s, seluruh 39 kanal gas finite dan nilai ≥ −1000. Satu rekaman tidak memiliki label terurai; 418 lainnya diekstrak. Batch Januari/Mei tidak masuk perbandingan Desember→April. LDA pada 10 kelas bersama menghasilkan 17,14% raw dan 19,29% SG, jauh lebih rendah daripada hasil dalam batch Desember. Perbedaan kelas dan protokol juga dapat berpengaruh; ini bukan bukti bahwa SG mengoreksi drift lintas-batch.')
img('pca_calibration_batch.png','Gambar 3. PCA deskriptif dua batch (289 rekaman kelas bersama).',4.6)
d.add_page_break();head('5. Fusi sensor dan keterbatasan Polymer')
para('Fruit: 872 kandidat objek-hari dibentuk berdasarkan identitas objek dan tanggal UTC. Sebanyak 673 unit dari 68 objek memenuhi syarat empat sensor dan label nonkosong yang konsisten. Sebanyak 183 dikeluarkan karena label ambigu/kosong dan 16 karena sensor tidak lengkap. Nilai yang tidak berlabel per baris tidak diimputasi; target hari diambil dari label nonkosong yang konsisten. GroupKFold memisahkan objek, bukan komoditas. Enam kanal NIR dan tiga kanal gas digabungkan pada level agregasi, tanpa interpolasi lintas hari.')
img('cm_fruit_filtered.png','Gambar 4. Confusion matrix k-NN Fruit, agregasi median; prediksi held-out object.',4.1)
para('Polymer: dokumentasi sumber menyatakan 80 titik per paparan/pemulihan (40 menit). Rekaman 3.800 sampel dipecah menjadi 47 blok kandidat, dengan 40 sampel sisa. Workbook hanya berisi sheet Raw Data tanpa pemetaan label siklus. Ekstraksi fitur dan PCA tetap dilakukan, tetapi alignment fase, identitas uap dan konsentrasi per blok belum terverifikasi. Tidak dilaporkan akurasi atau regresi Polymer.')
head('6. Reproduksibilitas dan pekerjaan tertunda')
para('Pengujian akhir: 16/16 lulus, termasuk fitur numerik, SG, DFT, gap/sentinel, normalisasi dari data latih, pemisahan grup, dan konsistensi keluaran. Log awal dipertahankan: satu ekspektasi integral trapesium salah (10); diperbaiki menjadi 8 berdasarkan perhitungan manual. Bukti komputasi berasal dari lingkungan pengujian, bukan screenshot laptop mahasiswa. Hasil, prediksi, lipatan, audit, dan 23 grafik tersedia pada paket.')
para('Cakupan yang belum selesai: deteksi transisi kualitas/TVC Beef, segmentasi dan label terverifikasi Polymer, koreksi drift berbasis gas acuan, pengujian ketahanan NH₃/H₂ terhadap derau, dan validasi sumber augmentasi. Implementasi Rust dan GUI belum diuji pada tahap ini. Rujukan: Ahmad Radhy (2026), Modul SPS Lanjut Pengolahan Sinyal E-Nose, Bab 5 dan 7; SPS 160 Slide Akademik; dokumentasi dataset asli.')
d.save(p/'Laporan_Tahap_08.docx')
