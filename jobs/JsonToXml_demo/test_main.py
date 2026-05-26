import importlib
import json
import sys
from unittest.mock import MagicMock, mock_open, patch

import pytest


MODULE_NAME = "JsonToXml_demo"


@pytest.fixture
def module():
    """Import and reload the target module for a clean test state."""
    if MODULE_NAME in sys.modules:
        mod = importlib.reload(sys.modules[MODULE_NAME])
    else:
        mod = importlib.import_module(MODULE_NAME)
    return mod


def test_find_input_files_returns_sorted_matching_files_only(module):
    """_find_input_files should return sorted file paths that match the filter and are files."""
    with patch.object(module.os, "listdir", return_value=["b.json", "a.json", "notes.txt", "subdir"]), \
         patch.object(module.os.path, "isfile", side_effect=lambda p: not p.endswith("subdir")):
        result = module._find_input_files("/tmp/in", "*.json")

    assert result == ["/tmp/in/a.json", "/tmp/in/b.json"]


def test_find_input_files_returns_empty_list_when_no_matches(module):
    """_find_input_files should return an empty list when nothing matches the filter."""
    with patch.object(module.os, "listdir", return_value=["a.txt", "b.csv"]), \
         patch.object(module.os.path, "isfile", return_value=True):
        result = module._find_input_files("/tmp/in", "*.json")

    assert result == []


def test_find_input_files_raises_and_logs_when_listdir_fails(module):
    """_find_input_files should re-raise exceptions from os.listdir and log them."""
    with patch.object(module.os, "listdir", side_effect=OSError("cannot list")), \
         patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(OSError, match="cannot list"):
            module._find_input_files("/bad/dir", "*.json")

    mock_exception.assert_called_once()


def test_read_file_text_returns_file_contents(module):
    """_read_file_text should return the text read from the file."""
    mocked_open = mock_open(read_data='{"invoiceId": 1}')
    with patch("builtins.open", mocked_open):
        result = module._read_file_text("/tmp/invoice.json")

    assert result == '{"invoiceId": 1}'
    mocked_open.assert_called_once_with("/tmp/invoice.json", "r", encoding="utf-8")


def test_read_file_text_raises_and_logs_when_open_fails(module):
    """_read_file_text should re-raise exceptions from open and log them."""
    with patch("builtins.open", side_effect=OSError("read failed")), \
         patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(OSError, match="read failed"):
            module._read_file_text("/tmp/missing.json")

    mock_exception.assert_called_once()


def test_parse_json_string_returns_dict_for_valid_json(module):
    """_parse_json_string should parse valid JSON text into a dictionary."""
    payload = '{"invoiceId": 123, "customerName": "Alice"}'

    result = module._parse_json_string(payload)

    assert result == {"invoiceId": 123, "customerName": "Alice"}


def test_parse_json_string_raises_and_logs_for_invalid_json(module):
    """_parse_json_string should re-raise JSON parsing errors and log them."""
    with patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(json.JSONDecodeError):
            module._parse_json_string("{invalid json}")

    mock_exception.assert_called_once()


def test_map_dict_to_xml_builds_expected_xml_for_complete_invoice(module):
    """_map_dict_to_xml should convert a complete invoice dictionary into XML."""
    invoice_data = {
        "invoiceId": 1001,
        "customerName": "Acme Corp",
        "invoiceTotal": 49.95,
        "currency": "USD",
        "lineItems": [
            {"sku": "ABC", "qty": 2, "unitPrice": 9.99},
            {"sku": "XYZ", "qty": 1, "unitPrice": 29.97},
        ],
    }

    result = module._map_dict_to_xml(invoice_data)

    assert result == (
        '<Invoice><InvoiceId>1001</InvoiceId><Customer>Acme Corp</Customer>'
        '<Total currency="USD">49.95</Total><Lines>'
        '<Line sku="ABC" qty="2" unitPrice="9.99" />'
        '<Line sku="XYZ" qty="1" unitPrice="29.97" />'
        '</Lines></Invoice>'
    )


def test_map_dict_to_xml_handles_missing_optional_fields(module):
    """_map_dict_to_xml should omit optional elements when source fields are missing."""
    result = module._map_dict_to_xml({})

    assert result == '<Invoice><Lines /></Invoice>'


def test_map_dict_to_xml_creates_total_with_currency_only_when_total_missing(module):
    """_map_dict_to_xml should create a Total element with only currency when invoiceTotal is missing."""
    result = module._map_dict_to_xml({"currency": "EUR", "lineItems": []})

    assert result == '<Invoice><Total currency="EUR" /><Lines /></Invoice>'


def test_map_dict_to_xml_creates_total_with_text_only_when_currency_missing(module):
    """_map_dict_to_xml should create a Total element with text only when currency is missing."""
    result = module._map_dict_to_xml({"invoiceTotal": 10, "lineItems": []})

    assert result == '<Invoice><Total>10</Total><Lines /></Invoice>'


def test_map_dict_to_xml_raises_and_logs_when_line_items_is_not_a_list(module):
    """_map_dict_to_xml should raise ValueError when lineItems is not a list."""
    with patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(ValueError, match="Expected 'lineItems' to be a list"):
            module._map_dict_to_xml({"lineItems": "not-a-list"})

    mock_exception.assert_called_once()


def test_map_dict_to_xml_raises_and_logs_when_line_item_is_not_an_object(module):
    """_map_dict_to_xml should raise ValueError when a line item is not a dictionary."""
    with patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(ValueError, match="Each item in 'lineItems' must be an object"):
            module._map_dict_to_xml({"lineItems": ["bad-item"]})

    mock_exception.assert_called_once()


def test_map_dict_to_xml_handles_partial_line_item_fields(module):
    """_map_dict_to_xml should include only present attributes for each line item."""
    result = module._map_dict_to_xml({"lineItems": [{"sku": "ONLYSKU"}, {"qty": 3}]})

    assert result == '<Invoice><Lines><Line sku="ONLYSKU" /><Line qty="3" /></Lines></Invoice>'


def test_print_xml_calls_print_with_xml_text(module):
    """_print_xml should send the XML text to stdout via print."""
    with patch("builtins.print") as mock_print:
        module._print_xml("<Invoice />")

    mock_print.assert_called_once_with("<Invoice />")


def test_print_xml_raises_and_logs_when_print_fails(module):
    """_print_xml should re-raise exceptions from print and log them."""
    with patch("builtins.print", side_effect=RuntimeError("stdout failed")), \
         patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(RuntimeError, match="stdout failed"):
            module._print_xml("<Invoice />")

    mock_exception.assert_called_once()


def test_json_to_xml_demo_returns_early_when_no_input_files(module):
    """JsonToXml_demo should log and return without further processing when no files are found."""
    with patch.object(module, "_find_input_files", return_value=[]), \
         patch.object(module, "_read_file_text") as mock_read, \
         patch.object(module.logger, "info") as mock_info:
        result = module.JsonToXml_demo()

    assert result is None
    mock_read.assert_not_called()
    assert any("No input files found" in str(call.args[0]) for call in mock_info.call_args_list)


def test_json_to_xml_demo_processes_multiple_files_in_order_without_deleting(module):
    """JsonToXml_demo should process each discovered file in order and not delete when disabled."""
    with patch.object(module, "DELETE_AFTER_READ", False), \
         patch.object(module, "_find_input_files", return_value=["/in/a.json", "/in/b.json"]), \
         patch.object(module, "_read_file_text", side_effect=["json-a", "json-b"]) as mock_read, \
         patch.object(module, "_parse_json_string", side_effect=[{"id": "a"}, {"id": "b"}]) as mock_parse, \
         patch.object(module, "_map_dict_to_xml", side_effect=["<A />", "<B />"]) as mock_map, \
         patch.object(module, "_print_xml") as mock_print, \
         patch.object(module.os, "remove") as mock_remove:
        result = module.JsonToXml_demo()

    assert result is None
    assert mock_read.call_args_list[0].args == ("/in/a.json",)
    assert mock_read.call_args_list[1].args == ("/in/b.json",)
    assert mock_parse.call_args_list[0].args == ("json-a",)
    assert mock_parse.call_args_list[1].args == ("json-b",)
    assert mock_map.call_args_list[0].args == ({"id": "a"},)
    assert mock_map.call_args_list[1].args == ({"id": "b"},)
    assert mock_print.call_args_list[0].args == ("<A />",)
    assert mock_print.call_args_list[1].args == ("<B />",)
    mock_remove.assert_not_called()


def test_json_to_xml_demo_deletes_file_after_processing_when_enabled(module):
    """JsonToXml_demo should delete processed files when DELETE_AFTER_READ is enabled."""
    with patch.object(module, "DELETE_AFTER_READ", True), \
         patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", return_value="json-a"), \
         patch.object(module, "_parse_json_string", return_value={"id": "a"}), \
         patch.object(module, "_map_dict_to_xml", return_value="<A />"), \
         patch.object(module, "_print_xml"), \
         patch.object(module.os, "remove") as mock_remove:
        module.JsonToXml_demo()

    mock_remove.assert_called_once_with("/in/a.json")


def test_json_to_xml_demo_raises_when_delete_fails(module):
    """JsonToXml_demo should re-raise deletion errors after logging them."""
    with patch.object(module, "DELETE_AFTER_READ", True), \
         patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", return_value="json-a"), \
         patch.object(module, "_parse_json_string", return_value={"id": "a"}), \
         patch.object(module, "_map_dict_to_xml", return_value="<A />"), \
         patch.object(module, "_print_xml"), \
         patch.object(module.os, "remove", side_effect=OSError("delete failed")), \
         patch.object(module.logger, "exception") as mock_exception:
        with pytest.raises(OSError, match="delete failed"):
            module.JsonToXml_demo()

    mock_exception.assert_called_once()


def test_json_to_xml_demo_propagates_read_errors_and_stops_processing(module):
    """JsonToXml_demo should propagate read errors and stop before downstream steps."""
    with patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", side_effect=OSError("read failed")), \
         patch.object(module, "_parse_json_string") as mock_parse:
        with pytest.raises(OSError, match="read failed"):
            module.JsonToXml_demo()

    mock_parse.assert_not_called()


def test_json_to_xml_demo_propagates_parse_errors_and_stops_before_mapping(module):
    """JsonToXml_demo should propagate parse errors and not attempt XML mapping."""
    with patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", return_value="bad-json"), \
         patch.object(module, "_parse_json_string", side_effect=ValueError("parse failed")), \
         patch.object(module, "_map_dict_to_xml") as mock_map:
        with pytest.raises(ValueError, match="parse failed"):
            module.JsonToXml_demo()

    mock_map.assert_not_called()


def test_json_to_xml_demo_propagates_mapping_errors_and_stops_before_print(module):
    """JsonToXml_demo should propagate mapping errors and not attempt printing."""
    with patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", return_value="json"), \
         patch.object(module, "_parse_json_string", return_value={"id": 1}), \
         patch.object(module, "_map_dict_to_xml", side_effect=ValueError("map failed")), \
         patch.object(module, "_print_xml") as mock_print:
        with pytest.raises(ValueError, match="map failed"):
            module.JsonToXml_demo()

    mock_print.assert_not_called()


def test_json_to_xml_demo_propagates_print_errors(module):
    """JsonToXml_demo should propagate print errors from the final output step."""
    with patch.object(module, "_find_input_files", return_value=["/in/a.json"]), \
         patch.object(module, "_read_file_text", return_value="json"), \
         patch.object(module, "_parse_json_string", return_value={"id": 1}), \
         patch.object(module, "_map_dict_to_xml", return_value="<Invoice />"), \
         patch.object(module, "_print_xml", side_effect=RuntimeError("print failed")):
        with pytest.raises(RuntimeError, match="print failed"):
            module.JsonToXml_demo()
