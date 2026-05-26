"""
JsonToXml_demo

Reads JSON invoice files from disk, converts invoice data to XML, and prints
XML to standard output.

The module is configured through environment variables that determine where
input files are read from, which files are selected, and whether processed
files are deleted after successful handling.

Environment Variables:
    INPUT_DIRECTORY: Directory to scan for input JSON files. Defaults to
        ``./input``.
    INPUT_FILE_FILTER: Filename pattern used to match input files. Defaults to
        ``*.json``.
    DELETE_AFTER_READ: Whether to delete each input file after it is processed.
        Interpreted case-insensitively; only ``"true"`` enables deletion.
        Defaults to ``false``.

Key Inputs:
    INPUT_DIRECTORY, INPUT_FILE_FILTER

Key Outputs:
    XML written to stdout
"""

import fnmatch
import json
import logging
import os
import sys
from typing import Any, Dict, List
from xml.etree.ElementTree import Element, SubElement, tostring

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

INPUT_DIRECTORY: str = os.environ.get("INPUT_DIRECTORY", "./input")
INPUT_FILE_FILTER: str = os.environ.get("INPUT_FILE_FILTER", "*.json")
DELETE_AFTER_READ: bool = os.environ.get("DELETE_AFTER_READ", "false").lower() == "true"


def _find_input_files(directory: str, file_filter: str) -> List[str]:
    """Find input files in a directory that match a filename pattern.

    The function lists the immediate contents of ``directory``, filters for
    regular files, applies the provided shell-style filename pattern, and
    returns the matching file paths in sorted order.

    Args:
        directory: Directory path to scan for candidate input files.
        file_filter: Shell-style filename pattern, such as ``*.json``.

    Returns:
        A sorted list of full file paths for matching files.

    Raises:
        Exception: Propagates any exception raised while listing the directory.
    """
    try:
        all_entries = os.listdir(directory)
    except Exception as exc:
        logger.exception("Failed in connector/shape 'Read JSON file from disk' while listing directory '%s'", directory)
        raise

    matched_files = [
        os.path.join(directory, entry)
        for entry in all_entries
        if os.path.isfile(os.path.join(directory, entry)) and fnmatch.fnmatch(entry, file_filter)
    ]
    return sorted(matched_files)


def _read_file_text(file_path: str) -> str:
    """Read a UTF-8 text file from disk.

    Args:
        file_path: Path to the file to read.

    Returns:
        The full file contents as a string.

    Raises:
        Exception: Propagates any exception raised while opening or reading the
            file.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as file_handle:
            return file_handle.read()
    except Exception as exc:
        logger.exception("Failed in connector/shape 'Read JSON file from disk' while reading file '%s'", file_path)
        raise


def _parse_json_string(json_text: str) -> Dict[str, Any]:
    """Parse a JSON string into a Python dictionary.

    Args:
        json_text: JSON document text expected to represent an object.

    Returns:
        The parsed JSON content as a dictionary.

    Raises:
        Exception: Propagates any exception raised by ``json.loads``.
    """
    try:
        return json.loads(json_text)
    except Exception as exc:
        logger.exception("Failed in shape 'Parse JSON string to dict'")
        raise


def _map_dict_to_xml(invoice_data: Dict[str, Any]) -> str:
    """Convert invoice dictionary data into an XML string.

    The generated XML uses an ``Invoice`` root element and maps selected fields
    from the source dictionary:

    * ``invoiceId`` -> ``Invoice/InvoiceId`` text
    * ``customerName`` -> ``Invoice/Customer`` text
    * ``invoiceTotal`` and ``currency`` -> ``Invoice/Total`` text and
      ``currency`` attribute
    * ``lineItems[]`` -> ``Invoice/Lines/Line`` elements with ``sku``, ``qty``,
      and ``unitPrice`` attributes

    Args:
        invoice_data: Parsed invoice data as a dictionary.

    Returns:
        A UTF-8 XML document serialized as a string.

    Raises:
        ValueError: If ``lineItems`` is not a list or if any item in
            ``lineItems`` is not a dictionary.
        Exception: Propagates any other exception raised during XML creation or
            serialization.
    """
    try:
        invoice_element = Element("Invoice")

        invoice_id_value = invoice_data.get("invoiceId")
        if invoice_id_value is not None:
            invoice_id_element = SubElement(invoice_element, "InvoiceId")
            invoice_id_element.text = str(invoice_id_value)

        customer_name_value = invoice_data.get("customerName")
        if customer_name_value is not None:
            customer_element = SubElement(invoice_element, "Customer")
            customer_element.text = str(customer_name_value)

        invoice_total_value = invoice_data.get("invoiceTotal")
        currency_value = invoice_data.get("currency")
        if invoice_total_value is not None or currency_value is not None:
            total_element = SubElement(invoice_element, "Total")
            if currency_value is not None:
                total_element.set("currency", str(currency_value))
            if invoice_total_value is not None:
                total_element.text = str(invoice_total_value)

        lines_element = SubElement(invoice_element, "Lines")
        line_items = invoice_data.get("lineItems", [])
        if not isinstance(line_items, list):
            raise ValueError("Expected 'lineItems' to be a list")

        # Each source lineItems[] object becomes one Invoice/Lines/Line element with mapped attributes.
        for line_item in line_items:
            if not isinstance(line_item, dict):
                raise ValueError("Each item in 'lineItems' must be an object")
            line_element = SubElement(lines_element, "Line")
            if line_item.get("sku") is not None:
                line_element.set("sku", str(line_item.get("sku")))
            if line_item.get("qty") is not None:
                line_element.set("qty", str(line_item.get("qty")))
            if line_item.get("unitPrice") is not None:
                line_element.set("unitPrice", str(line_item.get("unitPrice")))

        xml_bytes = tostring(invoice_element, encoding="utf-8")
        return xml_bytes.decode("utf-8")
    except Exception as exc:
        logger.exception("Failed in shape 'Convert dict to XML'")
        raise


def _print_xml(xml_text: str) -> None:
    """Print XML text to standard output.

    Args:
        xml_text: XML document text to print.

    Returns:
        None.

    Raises:
        Exception: Propagates any exception raised while printing.
    """
    try:
        print(xml_text)
    except Exception as exc:
        logger.exception("Failed in shape 'Print XML to stdout'")
        raise


def JsonToXml_demo() -> None:
    """Run the end-to-end JSON-to-XML processing job.

    The job performs the following steps:

    1. Logs job startup.
    2. Finds input files in ``INPUT_DIRECTORY`` matching ``INPUT_FILE_FILTER``.
    3. Reads each file as UTF-8 text.
    4. Parses the JSON payload into a dictionary.
    5. Maps the invoice dictionary to XML.
    6. Prints the XML to standard output.
    7. Optionally deletes the processed input file when
       ``DELETE_AFTER_READ`` is enabled.

    If no matching input files are found, the function logs that condition and
    returns without error.

    Returns:
        None.

    Raises:
        Exception: Propagates exceptions raised by file discovery, file reading,
            JSON parsing, XML conversion, output printing, or optional file
            deletion.
    """
    logger.info("Starting job 'JsonToXml_demo'")

    logger.info("Shape start: Read JSON file from disk")
    input_files = _find_input_files(INPUT_DIRECTORY, INPUT_FILE_FILTER)

    if not input_files:
        logger.info(
            "No input files found in directory '%s' matching filter '%s'",
            INPUT_DIRECTORY,
            INPUT_FILE_FILTER,
        )
        return

    for input_file_path in input_files:
        logger.info("Processing file '%s'", input_file_path)

        json_text = _read_file_text(input_file_path)

        logger.info("Shape progress: Parse JSON string to dict")
        parsed_json = _parse_json_string(json_text)

        logger.info("Shape progress: Convert dict to XML")
        xml_output = _map_dict_to_xml(parsed_json)

        logger.info("Shape progress: Print XML to stdout")
        _print_xml(xml_output)

        if DELETE_AFTER_READ:
            try:
                os.remove(input_file_path)
                logger.info("Deleted input file after read: '%s'", input_file_path)
            except Exception as exc:
                logger.exception("Failed in connector/shape 'Read JSON file from disk' while deleting file '%s'", input_file_path)
                raise

    logger.info("Completed job 'JsonToXml_demo'")


if __name__ == "__main__":
    JsonToXml_demo()