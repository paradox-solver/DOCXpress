import os
import sys
import tempfile
from typing import Optional
from src.utils import logger


def convert_docx_to_pdf(docx_path: str) -> bool:
    """
    WillDOCXfile converted toPDF

    Args:
        docx_path: inputDOCXfile path
        pdf_path: OutputPDFfile path

    Returns:
        bool: Is the conversion successful?
    """

    pdf_temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = pdf_temp_file.name
    pdf_temp_file.close()

    logger.debug(f"🔄 startPDFConvert: {docx_path} -> {pdf_path}")

    # Check input file
    if not os.path.exists(docx_path):
        logger.debug(f"❌ Input file does not exist: {docx_path}")
        return False

    try:
        # method1: Try usingAspose.Words（recommend）
        _convert_with_aspose(docx_path, pdf_path)
        return pdf_path

    except Exception as e:
        logger.debug(f"❌ PDFConversion failed: {e}")

        # method2: Try alternatives（Can be expanded if needed）
        try:
            _convert_with_backup_method(docx_path, pdf_path)
            return pdf_path
        except:
            return None


def _convert_with_aspose(docx_path: str, pdf_path: str) -> bool:
    """useAspose.WordsMake a conversion"""
    try:
        import aspose.words as aw

        logger.debug("🔧 useAspose.WordsconductPDFConvert...")

        # loadDOCXdocument
        doc = aw.Document(docx_path)
        logger.debug(
            f"✅ Document loaded successfully，Number of pages: {doc.page_count}"
        )

        # ConfigurationPDFSave options
        save_options = aw.saving.PdfSaveOptions()
        save_options.compliance = aw.saving.PdfCompliance.PDF17

        # save asPDF
        doc.save(pdf_path, save_options)
        logger.debug(f"✅ PDFSave completed: {pdf_path}")

        # Verify output file
        if os.path.exists(pdf_path):
            file_size = os.path.getsize(pdf_path)
            logger.debug(f"📊 PDFfile size: {file_size} byte")
            return file_size > 0

        return False

    except ImportError:
        logger.debug("❌ Aspose.WordsNot installed")
        logger.debug("💡 Installation command: pip install aspose-words")
        return False
    except Exception as e:
        logger.debug(f"❌ Aspose.Wordsconversion error: {e}")
        return False


def _convert_with_backup_method(docx_path: str, pdf_path: str) -> bool:
    """Alternate conversion method"""
    logger.debug("🔧 try alternativePDFConversion method...")

    try:
        # method2: Try usingdocx2pdf（needMicrosoft Word）
        try:
            from docx2pdf import convert

            convert(docx_path, pdf_path)
            logger.debug("✅ usedocx2pdfConversion successful")
            return os.path.exists(pdf_path)
        except ImportError:
            logger.debug("❌ docx2pdfNot installed")
            pass

        # method3: Try usingpython-docxandreportlab
        try:
            from docx import Document
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas

            doc = Document(docx_path)
            c = canvas.Canvas(pdf_path, pagesize=letter)

            y = 750
            for para in doc.paragraphs:
                if y < 50:
                    c.showPage()
                    y = 750

                c.drawString(
                    50, y, para.text[:100]
                )  # Simple example，Actually requires more complex processing
                y -= 20

            c.save()
            logger.debug("✅ usereportlabgeneratePDF（Basic version）")
            return os.path.exists(pdf_path)

        except ImportError:
            logger.debug("❌ reportlabNot installed")
            pass

        return False

    except Exception as e:
        logger.debug(f"❌ Alternate conversion method failed: {e}")
        return False


def check_dependencies() -> dict:
    """examinePDFDependencies required for conversion"""
    dependencies = {"aspose-words": False, "docx2pdf": False, "reportlab": False}

    try:
        import aspose.words

        dependencies["aspose-words"] = True
    except ImportError:
        pass

    try:
        import docx2pdf

        dependencies["docx2pdf"] = True
    except ImportError:
        pass

    try:
        import reportlab

        dependencies["reportlab"] = True
    except ImportError:
        pass

    return dependencies


if __name__ == "__main__":
    # testPDFConvert
    if len(sys.argv) >= 3:
        docx_file = sys.argv[1]
        pdf_file = sys.argv[2]

        if os.path.exists(docx_file):
            logger.debug("🔍 Check dependencies...")
            deps = check_dependencies()
            logger.debug(f"dependency state: {deps}")

            success = convert_docx_to_pdf(docx_file, pdf_file)
            logger.debug(f"Conversion result: {'success' if success else 'fail'}")
        else:
            logger.debug(f"❌ File does not exist: {docx_file}")
    else:
        logger.debug("usage: python pdf_converter.py <input.docx> <output.pdf>")
