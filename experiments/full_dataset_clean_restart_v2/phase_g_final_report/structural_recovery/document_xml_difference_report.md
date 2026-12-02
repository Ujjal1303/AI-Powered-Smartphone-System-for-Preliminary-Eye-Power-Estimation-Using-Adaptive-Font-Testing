# Document XML Difference Report (Phase G.4)

Read-only comparison; no files modified.

## Part-level comparison
| Part | Identical | Checkpoint bytes | Failed bytes |
|---|---:|---:|---:|
| word/styles.xml | False | 348821 | 338787 |
| word/settings.xml | False | 835 | 3064 |
| word/_rels/document.xml.rels | False | 5543 | 6728 |
| word/header1.xml | False | 1056 | 2531 |
| word/footer1.xml | False | 2132 | 2531 |
| word/numbering.xml | False | 16163 | 18631 |

## Key observations
- `word/document.xml` changed. Styles/settings/rels/header/footer/numbering were byte-identical in compared parts.
- Heading sequence diverged at Abstract: 3 inserted body paragraphs became Heading 1, shifting subsequent headings.
- Field/TOC XML structures dropped sharply, consistent with plain-text Range.Text replacement.

## Diff excerpt
```diff
--- 
+++ 
@@ -1,15 +1,12 @@
-<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
-<w:document xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w10="urn:schemas-microsoft-com:office:word" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml" mc:Ignorable="w14 wp14 w15">
+<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
+<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" xmlns:cx="http://schemas.microsoft.com/office/drawing/2014/chartex" xmlns:cx1="http://schemas.microsoft.com/office/drawing/2015/9/8/chartex" xmlns:cx2="http://schemas.microsoft.com/office/drawing/2015/10/21/chartex" xmlns:cx3="http://schemas.microsoft.com/office/drawing/2016/5/9/chartex" xmlns:cx4="http://schemas.microsoft.com/office/drawing/2016/5/10/chartex" xmlns:cx5="http://schemas.microsoft.com/office/drawing/2016/5/11/chartex" xmlns:cx6="http://schemas.microsoft.com/office/drawing/2016/5/12/chartex" xmlns:cx7="http://schemas.microsoft.com/office/drawing/2016/5/13/chartex" xmlns:cx8="http://schemas.microsoft.com/office/drawing/2016/5/14/chartex" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:aink="http://schemas.microsoft.com/office/drawing/2016/ink" xmlns:am3d="http://schemas.microsoft.com/office/drawing/2017/model3d" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:w10="urn:schemas-microsoft-com:office:word" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml" xmlns:w16cex="http://schemas.microsoft.com/office/word/2018/wordml/cex" xmlns:w16cid="http://schemas.microsoft.com/office/word/2016/wordml/cid" xmlns:w16="http://schemas.microsoft.com/office/word/2018/wordml" xmlns:w16sdtdh="http://schemas.microsoft.com/office/word/2020/wordml/sdtdatahash" xmlns:w16se="http://schemas.microsoft.com/office/word/2015/wordml/symex" xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" mc:Ignorable="w14 w15 w16se w16cid w16 w16cex w16sdtdh wp14">
 <w:body>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="160" w:after="60"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="62D03C5A" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:before="160" w:after="60" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="41"/>
@@ -18,14 +15,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="160"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="69A82AA0" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="160" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="28"/>
@@ -34,14 +28,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="20"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="73782579" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="20" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="24"/>
@@ -50,14 +41,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="20"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="63427BA1" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="20" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="24"/>
@@ -66,14 +54,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="20"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="088DC641" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="20" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="24"/>
@@ -82,14 +67,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="20"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="41FB5B45" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="20" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="24"/>
@@ -98,14 +80,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="20"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="62E92D9F" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="20" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="24"/>
@@ -114,14 +93,11 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="100" w:after="80"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:p w14:paraId="26881883" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:before="100" w:after="80" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:b/>
 <w:sz w:val="28"/>
@@ -130,30 +106,29 @@
 </w:r>
 </w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="160"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
-<w:b w:val="false"/>
+<w:p w14:paraId="4E2114B5" w14:textId="77777777" w:rsidR="00FA21CD" w:rsidRDefault="00D9695F">
+<w:pPr>
+<w:spacing w:after="160" w:line="240" w:lineRule="auto"/>
+<w:jc w:val="center"/>
+</w:pPr>
+<w:r>
+<w:rPr>
 <w:sz w:val="24"/>
 </w:rPr>
-<w:t>This Report is Presented in Partial Fulfillment of the Requirements for the Degree of Bachelor of Science in Computer Science and Engineering</w:t>
-</w:r>
-</w:p>
-<w:p>
-<w:pPr>
-<w:pStyle w:val="Normal"/>
-<w:spacing w:lineRule="auto" w:line="240" w:before="80" w:after="60"/>
-<w:jc w:val="center"/>
-<w:rPr/>
-</w:pPr>
-<w:r>
-<w:rPr>
-<w:rFonts w:eastAsia="Century" w:cs="Century"/>
+<w:t xml:space="preserve">This </w:t>
+</w:r>
+<w:r>
```