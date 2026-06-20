import sys
sys.path.insert(0, ".")
from services.pdf_parser import extract_text_from_pdf
pdf = r"D:\毕设\北方大学\基于开源大语言模型的智能学术助手\代码\基于开源大语言模型的智能学术助手\新建-DOC-文档_1.pdf"
text = extract_text_from_pdf(pdf)
print(f"总字符数: {len(text)}")
print(text)
