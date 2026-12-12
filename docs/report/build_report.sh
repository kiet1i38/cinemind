#!/bin/sh
# Build cinemind-data-mining-report.docx from the Markdown source.
# Needs pandoc 3.x on PATH, or PANDOC=/path/to/pandoc. Redraw figures first with make_figures.py.
set -eu
cd "$(dirname "$0")"
"${PANDOC:-pandoc}" cinemind-data-mining-report.md -o cinemind-data-mining-report.docx \
	--toc --number-sections --reference-doc=reference.docx --resource-path=.
# Write the table of contents as linked entries, so Google Docs and other editors that
# do not run Word fields still show it, and ask Word to refresh it with page numbers on open.
python3 - cinemind-data-mining-report.docx <<'PY'
import re, shutil, sys, tempfile, zipfile
from xml.sax.saxutils import escape


def toc_entries(xml):
	entries = []
	pattern = r'<w:bookmarkStart w:id="\d+" w:name="([^"]+)" />\s*<w:p><w:pPr><w:pStyle w:val="Heading([12])" />.*?</w:p>'
	for match in re.finditer(pattern, xml, re.S):
		anchor, level = match.group(1), int(match.group(2))
		body = match.group(0).split("</w:pPr>", 1)[1].replace("<w:tab />", "<w:t>  </w:t>")
		text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", body))
		indent = 0 if level == 1 else 440
		entries.append((anchor, level, indent, text))
	return entries


def fill_toc(xml):
	empty = ('<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true" /><w:instrText xml:space="preserve">'
		'TOC \\o &quot;1-3&quot; \\h \\z \\u</w:instrText><w:fldChar w:fldCharType="separate" />'
		'<w:fldChar w:fldCharType="end" /></w:r></w:p>')
	if empty not in xml:
		raise SystemExit("table of contents field not found; pandoc output changed")
	entries = toc_entries(xml)
	paragraphs = []
	for index, (anchor, level, indent, text) in enumerate(entries):
		start = ('<w:r><w:fldChar w:fldCharType="begin" w:dirty="true" /><w:instrText xml:space="preserve">'
			'TOC \\o &quot;1-2&quot; \\h \\z \\u</w:instrText><w:fldChar w:fldCharType="separate" /></w:r>') if index == 0 else ""
		end = '<w:r><w:fldChar w:fldCharType="end" /></w:r>' if index == len(entries) - 1 else ""
		bold = "<w:b />" if level == 1 else ""
		bold = f'<w:rPr>{bold}<w:color w:val="000000" /><w:u w:val="none" /></w:rPr>'
		paragraphs.append(f'<w:p><w:pPr><w:pStyle w:val="TOC{level}" /><w:spacing w:after="60" /><w:ind w:left="{indent}" /></w:pPr>'
			f'{start}<w:hyperlink w:anchor="{anchor}" w:history="1"><w:r>{bold}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:hyperlink>{end}</w:p>')
	return xml.replace(empty, "".join(paragraphs)), len(entries)


path = sys.argv[1]
tmp = tempfile.mktemp(suffix=".docx")
with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
	for item in src.infolist():
		data = src.read(item.filename)
		if item.filename == "word/settings.xml" and b"updateFields" not in data:
			data = data.replace(b"</w:settings>", b'<w:updateFields w:val="true"/></w:settings>')
		if item.filename == "word/document.xml":
			text, count = fill_toc(data.decode("utf-8"))
			print(f"table of contents: {count} entries")
			data = text.encode("utf-8")
		dst.writestr(item, data)
shutil.move(tmp, path)
PY
echo "wrote $(pwd)/cinemind-data-mining-report.docx (open in Word and accept the prompt to update the table of contents)"
