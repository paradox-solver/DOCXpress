from docx import Document
import html
import tempfile
import os
import uuid
from typing import Dict, Any, List, Tuple
from src.utils import logger


class DocxParser:

    @classmethod
    def extract_content(cls, docx_path) -> Dict[str, Any]:
        """Extract document content structure，reserverunformat information"""
        doc = Document(docx_path)
        content = {"paragraphs": [], "tables": [], "session_id": str(uuid.uuid4())}

        # Extract paragraphs - reserverunstructure
        para_index = 0
        for para_idx, paragraph in enumerate(doc.paragraphs):
            text = paragraph.text.strip()
            if text:
                is_editable = cls._is_editable_text(text)

                # extractruninformation
                runs = []
                for run_idx, run in enumerate(paragraph.runs):
                    runs.append(
                        {
                            "id": f"run_{para_idx}_{run_idx}",
                            "text": run.text,
                            "bold": run.bold,
                            "italic": run.italic,
                            "underline": run.underline,
                            "font_name": run.font.name if run.font.name else None,
                            "font_size": run.font.size.pt if run.font.size else None,
                            "font_color": cls._get_font_color(run),
                        }
                    )

                content["paragraphs"].append(
                    {
                        "id": f"para_{para_index}",
                        "text": text,  # Keep full text for display
                        "runs": runs,  # New：saverunstructure
                        "editable": is_editable,
                        "style": paragraph.style.name if paragraph.style else "Normal",
                    }
                )
                para_index += 1

        # Extract form - Simple processing of merged cells
        table_index = 0
        for table in doc.tables:

            table_data = {"id": f"table_{table_index}", "rows": []}
            seen_cells_in_table = {}
            for row_idx, row in enumerate(table.rows):
                row_data = []
                actual_col_idx = 0

                for cell in row.cells:

                    # Check whether this cell object has already appeared in the table
                    if cell._tc in seen_cells_in_table:
                        # Add empty placeholder
                        row_data.append(
                            {
                                "id": f"cell_{table_index}_{row_idx}_{actual_col_idx}",
                                "text": "",
                                "runs": [],  # nullrunlist
                                "editable": False,
                                "row": row_idx,
                                "col": actual_col_idx,
                                "is_placeholder": True,
                            }
                        )
                        actual_col_idx += 1
                        continue

                    # Record new cell
                    seen_cells_in_table[cell._tc] = (row_idx, actual_col_idx)

                    cell_text = cell.text.strip()
                    is_editable = cls._is_editable_text(cell_text)

                    # Extract the cellruninformation（from the first paragraph）
                    runs = []
                    if cell.paragraphs:
                        # Usually the cell has only one paragraph
                        for para_idx, para in enumerate(cell.paragraphs):
                            for run_idx, run in enumerate(para.runs):
                                runs.append(
                                    {
                                        "id": f"run_{para_idx}_{run_idx}",
                                        "text": run.text,
                                        "bold": run.bold,
                                        "italic": run.italic,
                                        "underline": run.underline,
                                        "font_name": (
                                            run.font.name if run.font.name else None
                                        ),
                                        "font_size": (
                                            run.font.size.pt if run.font.size else None
                                        ),
                                        "font_color": cls._get_font_color(run),
                                    }
                                )

                    row_data.append(
                        {
                            "id": f"cell_{table_index}_{row_idx}_{actual_col_idx}",
                            "text": cell_text,
                            "runs": runs,  # New：saverunstructure
                            "editable": is_editable,
                            "row": row_idx,
                            "col": actual_col_idx,
                            "is_placeholder": False,
                        }
                    )

                    actual_col_idx += 1

                table_data["rows"].append(row_data)

            content["tables"].append(table_data)
            table_index += 1
        return content

    @classmethod
    def _get_font_color(cls, run):
        """Get font color"""
        try:
            if run.font.color and run.font.color.rgb:
                # returnRGBcolor value，like "FF0000" Represents red
                return str(run.font.color.rgb)
        except:
            pass
        return None

    @classmethod
    def _is_editable_text(cls, text: str) -> bool:
        """Determine whether text is editable"""
        if text:
            return True

        editable_indicators = [
            "fill in",
            "enter",
            "Please fill in",
            "Please enter",
            "______",
            "：",
            ":",
            "?",
            "？",
            "（Please fill in）",
            "(Please fill in)",
            "【Please fill in】",
            "[Please fill in]",
        ]

        text_lower = text.lower()
        return False

    @classmethod
    def export_changes(cls, docx_path: str, changes: Dict[str, str]) -> str:
        """Apply changes and save to temporary file - andextract_contentCompletely consistent structure"""
        # Create temporary files
        docx_temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        save_path = docx_temp_file.name
        docx_temp_file.close()

        # Load document
        doc = Document(docx_path)
        # 1. Extract original content and mergechanges
        original_content = cls.extract_content(docx_path)
        merged_content = cls.merge_changes_into_content(original_content, changes)

        logger.debug(f"📊 merged_content Include:")
        logger.debug(
            f"  - Number of paragraphs: {len(merged_content.get('paragraphs', []))}"
        )
        logger.debug(f"  - Number of tables: {len(merged_content.get('tables', []))}")

        # 2. Create paragraph mapping
        merged_paragraphs = {}
        for para in merged_content.get("paragraphs", []):
            merged_paragraphs[para["id"]] = para

        # 3. Create table mapping
        merged_tables = {}
        for table in merged_content.get("tables", []):
            table_id = table["id"]
            merged_tables[table_id] = {}
            for row_idx, row in enumerate(table.get("rows", [])):
                for cell in row:
                    cell_id = cell["id"]
                    merged_tables[table_id][cell_id] = cell

        # 4. Update paragraph - Complete imitationextract_contentcounting method
        para_index = 0  # non-empty paragraph count
        for para_abs_idx, paragraph in enumerate(doc.paragraphs):
            text = paragraph.text.strip()
            if text:
                para_id = f"para_{para_index}"

                if para_id in merged_paragraphs:
                    merged_para = merged_paragraphs[para_id]
                    new_text = merged_para.get("text", "")

                    cls._export_paragraph(paragraph, merged_para["runs"])

                    logger.debug(
                        f"📝 Update paragraph {para_id}: '{new_text[:30]}{'...' if len(new_text) > 30 else ''}'"
                    )

                para_index += 1

        # 5. Update table - Complete imitationextract_contentof cellsIDGeneration method
        table_index = 0
        for table in doc.tables:
            table_id = f"table_{table_index}"

            if table_id not in merged_tables:
                table_index += 1
                continue

            logger.debug(f"\n📋 Processing forms {table_id}")

            # imitateextract_contentprocessing logic
            seen_cells_in_table = {}  # Track processed cells（Handle merged cells）
            merged_cells_in_table = merged_tables[table_id]

            # Iterate over table rows
            for row_idx, row in enumerate(table.rows):
                actual_col_idx = (
                    0  # actual column index（Skip merged cell placeholders）
                )

                # Iterate over cells in a row
                for cell in row.cells:
                    # Check if it is a merged cell（seen）
                    if cell._tc in seen_cells_in_table:
                        # This is a placeholder for merged cells
                        # Find the correspondingmergedcell（placeholder）
                        placeholder_id = (
                            f"cell_{table_index}_{row_idx}_{actual_col_idx}"
                        )

                        if placeholder_id in merged_cells_in_table:
                            merged_cell = merged_cells_in_table[placeholder_id]
                            if merged_cell.get("is_placeholder", False):
                                # Skip placeholder cells，Not updated
                                logger.debug(
                                    f"  ⏭️  Skip placeholder cells {placeholder_id}"
                                )

                        actual_col_idx += 1
                        continue

                    # new cell，record it
                    seen_cells_in_table[cell._tc] = (row_idx, actual_col_idx)

                    # Build cellsID - Must be withextract_contentcompletely consistent
                    cell_id = f"cell_{table_index}_{row_idx}_{actual_col_idx}"

                    # existmerged_contentFind the corresponding cell in
                    if cell_id in merged_cells_in_table:
                        merged_cell = merged_cells_in_table[cell_id]
                        new_text = merged_cell.get("text", "")

                        # Get the first paragraph of a cell
                        if cell.paragraphs:
                            cls._export_cell(cell.paragraphs, merged_cell["runs"])
                        else:
                            cell.add_paragraph(new_text)

                        logger.debug(
                            f"  ✅ Update cell {cell_id}: '{new_text[:30]}{'...' if len(new_text) > 30 else ''}'"
                        )
                    else:
                        logger.debug(f"  ⚠️  No matching cell found: {cell_id}")

                    actual_col_idx += 1

            table_index += 1

        # 6. save document
        doc.save(save_path)
        logger.debug(f"\n✅ Save the document to: {save_path}")
        logger.debug(f"📊 statistics: paragraph {para_index}, sheet {table_index}")

        return save_path

    @classmethod
    def _export_paragraph(cls, paragraph, original_runs: List[Dict]):
        """
        useoriginal_runsStructural update paragraph - Simplified version
        """

        # according tooriginal_runsAdd torun
        for run_idx, original_run in enumerate(original_runs):
            run_text = original_run.get("text", "")
            if run_text:
                paragraph.runs[run_idx].text = run_text

    @classmethod
    def _export_cell(cls, paragraphs, original_runs: List[Dict]):
        """
        useoriginal_runsStructural update paragraph（Support multiple paragraphs）
        original_runsinrun_idFormat: run_Paragraph number_runNumber，like run_0_0, run_0_1, run_1_0
        """

        # 1. Group by paragraphoriginal_runs
        runs_by_paragraph = {}

        for run_data in original_runs:
            run_id = run_data.get("id", "")

            if not run_id.startswith("run_"):
                continue

            # parserun_id: run_Paragraph number_runNumber
            parts = run_id.split("_")
            if len(parts) >= 3:
                try:
                    para_idx = int(parts[1])  # paragraph index
                    run_idx = int(parts[2])  # runIndex within paragraph

                    if para_idx not in runs_by_paragraph:
                        runs_by_paragraph[para_idx] = []

                    # Keeprunorder
                    runs_by_paragraph[para_idx].append(
                        {"run_idx": run_idx, "data": run_data}
                    )
                except (ValueError, IndexError):
                    logger.debug(f"⚠️  Unable to parserun_id: {run_id}")

        # 2. Sort by paragraph index
        sorted_para_indices = sorted(runs_by_paragraph.keys())

        # 4. Update each paragraph
        for para_idx in sorted_para_indices:
            if para_idx >= len(paragraphs):
                logger.debug(f"⚠️  paragraph index {para_idx} out of range")
                continue

            paragraph = paragraphs[para_idx]
            runs_data = runs_by_paragraph[para_idx]

            # according torun_idxsort
            runs_data.sort(key=lambda x: x["run_idx"])

            # Add torunto paragraph
            for run_info in runs_data:
                run_text = run_info["data"].get("text", "")
                if run_text or run_info["data"].get("text", "") == "":
                    paragraph.runs[run_info["run_idx"]].text = run_text

    @classmethod
    def get_document_stats(cls, docx_path) -> Dict[str, int]:
        """Get document statistics"""
        content = cls.extract_content(docx_path)

        # Calculate the number of editable areas
        editable_paras = len([p for p in content["paragraphs"] if p["editable"]])
        editable_cells = 0
        for table in content["tables"]:
            for row in table["rows"]:
                editable_cells += len([c for c in row if c["editable"]])

        return {
            "total_paragraphs": len(content["paragraphs"]),
            "total_tables": len(content["tables"]),
            "editable_paragraphs": editable_paras,
            "editable_cells": editable_cells,
            "total_editable": editable_paras + editable_cells,
        }

    @classmethod
    def merge_changes_into_content(
        cls, content: Dict[str, Any], changes: Dict[str, Dict[str, str]]
    ) -> Dict[str, Any]:
        """
        Efficient merge：Create firstrunmapping，Then batch update
        """
        import copy

        # 1. deep copy
        merged_content = copy.deepcopy(content)

        if not changes:
            return merged_content

        logger.debug(f"🔄 Start an efficient merge...")

        # 2. Establishrun_idarriverunObject mapping
        run_mapping = {}

        # Mapping paragraphsrun
        for para in merged_content["paragraphs"]:
            for run in para.get("runs", []):
                container_id = para["id"]
                run_id = run["id"]
                full_id = f"{container_id}|{run_id}"
                run_mapping[full_id] = run

        # Map table cellsrun
        for table in merged_content["tables"]:
            for row in table["rows"]:
                for cell in row:
                    for run in cell.get("runs", []):
                        container_id = cell["id"]
                        run_id = run["id"]
                        full_id = f"{container_id}|{run_id}"
                        run_mapping[full_id] = run

        logger.debug(f"  Established {len(run_mapping)} indivualrunmapping")

        # 3. applicationchanges
        updated_count = 0

        for container_id, run_changes in changes.items():
            for run_id, new_text in run_changes.items():
                full_id = f"{container_id}|{run_id}"

                if full_id in run_mapping:
                    run = run_mapping[full_id]
                    if run["text"] != new_text:
                        run["text"] = new_text
                        updated_count += 1
                        logger.debug(
                            f"  ✅ renew {full_id}: '{run['text']}' -> '{new_text}'"
                        )
                else:
                    logger.debug(f"  ⚠️ not foundrun: {full_id}")

        # 4. Update the overall text of the container
        # Update paragraph
        for para in merged_content["paragraphs"]:
            if para.get("runs"):
                para["text"] = "".join(run["text"] for run in para["runs"])

        # Update table cells
        for table in merged_content["tables"]:
            for row in table["rows"]:
                for cell in row:
                    if cell.get("runs"):
                        cell["text"] = "".join(run["text"] for run in cell["runs"])

        logger.debug(f"✅ Merge completed，updated {updated_count} indivualrun")
        return merged_content
