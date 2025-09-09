from langchain_openai import ChatOpenAI
from langchain.output_parsers import StructuredOutputParser, ResponseSchema
from langchain.prompts import ChatPromptTemplate

from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker
import os

# ====== SET API KEY ======
# Pastikan API key sudah di-export ke environment variable:
# Windows (PowerShell): setx OPENAI_API_KEY "API_KEY"

# ---------------------------
# 1. Koneksi ke MySQL via SQLAlchemy
# ---------------------------
DATABASE_URL = "mysql+mysqlconnector://root:@localhost:3306/math_solver"

engine = create_engine(DATABASE_URL, echo=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)
session = SessionLocal()

# ---------------------------
# 2. Definisi Model ORM
# ---------------------------
class HasilPerhitungan(Base):
    __tablename__ = "hasil_perhitungan"
    id = Column(Integer, primary_key=True, autoincrement=True)
    pertanyaan = Column(Text)
    rumus = Column(Text)
    langkah = Column(Text)
    hasil = Column(String(100))

# Buat tabel kalau belum ada
Base.metadata.create_all(engine)

# ---------------------------
# 3. Definisikan LLM
# ---------------------------
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# ---------------------------
# 4. Definisikan schema structured output
# ---------------------------
response_schemas = [
    ResponseSchema(name="rumus", description="Rumus matematika yang digunakan"),
    ResponseSchema(name="langkah", description="Langkah-langkah perhitungan"),
    ResponseSchema(name="hasil", description="Hasil akhir perhitungan"),
]

parser = StructuredOutputParser.from_response_schemas(response_schemas)
format_instructions = parser.get_format_instructions()

# ---------------------------
# 5. Prompt & Input
# ---------------------------
question = "Hitung tinggi segitiga dengan luas 60 cm² dan panjang alas 10 cm"

prompt = ChatPromptTemplate.from_template(
    "Kamu adalah asisten matematika.\n"
    "Pertanyaan: {question}\n\n"
    "Berikan jawaban dalam format berikut:\n{format_instructions}"
)

_input = prompt.format_messages(
    question=question,
    format_instructions=format_instructions
)

output = llm.invoke(_input)
parsed_output = parser.parse(output.content)

print(parsed_output)

# ---------------------------
# 6. Simpan ke Database MySQL
# ---------------------------
new_record = HasilPerhitungan(
    pertanyaan=question,
    rumus=parsed_output["rumus"],
    langkah=parsed_output["langkah"],
    hasil=parsed_output["hasil"]
)
session.add(new_record)
session.commit()

print("✅ Data berhasil disimpan ke MySQL!")

# ---------------------------
# 7. Cek isi DB
# ---------------------------
# cek isi DB dan tampilkan dengan nomor urut rapat

for row in session.query(HasilPerhitungan).all():
    print(f"[{row.id}] {row.pertanyaan} = {row.hasil}")