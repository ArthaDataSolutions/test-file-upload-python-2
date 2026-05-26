# JsonToXml_demo Module Reference

## Purpose

`JsonToXml_demo` is a small batch-style Python module that reads one or more JSON files from a configured input directory, converts invoice-shaped JSON objects into XML, and writes the resulting XML documents to standard output.

It is designed as a simple file-driven integration flow with logging around each major processing step.

## Data Flow

The module processes data in the following order:

1. **Discover input files**
   - Reads the configured input directory.
   - Filters entries using a shell-style filename pattern such as `*.json`.
   - Sorts the matching file paths.

2. **Read file contents**
   - Opens each matching file as UTF-8 text.

3. **Parse JSON**
   - Converts the file text into a Python dictionary using `json.loads()`.

4. **Map invoice JSON to XML**
   - Builds an `Invoice` XML document.
   - Maps top-level invoice fields and line items.

5. **Emit XML**
   - Prints the serialized XML string to stdout.

6. **Optional cleanup**
   - Deletes the processed input file if configured to do so.

## XML Mapping

Given an input object like:

```json
{
  "invoiceId": "INV-1001",
  "customerName": "Acme Corp",
  "invoiceTotal": 125.50,
  "currency": "USD",
  "lineItems": [
    {"sku": "ABC", "qty": 2, "unitPrice": 25.00},
    {"sku": "XYZ", "qty": 3, "unitPrice": 25.17}
  ]
}
```

The module produces XML in this shape:

```xml
<Invoice>
  <InvoiceId>INV-1001</InvoiceId>
  <Customer>Acme Corp</Customer>
  <Total currency="USD">125.5</Total>
  <Lines>
    <Line sku="ABC" qty="2" unitPrice="25.0" />
    <Line sku="XYZ" qty="3" unitPrice="25.17" />
  </Lines>
</Invoice>
```

Notes:
- `Lines` is always created, even if `lineItems` is missing or empty.
- `invoiceId`, `customerName`, `invoiceTotal`, and `currency` are only emitted when present and not `None`.
- Each `lineItems` entry must be a JSON object.

## Function Reference

| Name | Description | Inputs | Returns |
|---|---|---|---|
| `_find_input_files` | Lists and filters files in the input directory. | `directory: str`, `file_filter: str` | `List[str]` |
| `_read_file_text` | Reads a UTF-8 text file from disk. | `file_path: str` | `str` |
| `_parse_json_string` | Parses JSON text into a Python dictionary. | `json_text: str` | `Dict[str, Any]` |
| `_map_dict_to_xml` | Converts invoice dictionary data into XML text. | `invoice_data: Dict[str, Any]` | `str` |
| `_print_xml` | Prints XML text to stdout. | `xml_text: str` | `None` |
| `JsonToXml_demo` | Runs the full job from file discovery through optional deletion. | None | `None` |

## Configuration / Environment Variables

The module reads configuration at import time from environment variables:

| Variable | Default | Description |
|---|---|---|
| `INPUT_DIRECTORY` | `./input` | Directory scanned for input files. |
| `INPUT_FILE_FILTER` | `*.json` | Shell-style filename pattern used to select files. |
| `DELETE_AFTER_READ` | `false` | If set to `true` (case-insensitive), deletes each processed file after successful output. |

### Operational Considerations

- `INPUT_DIRECTORY` is used directly as a filesystem path and is not validated.
- `DELETE_AFTER_READ=true` permanently removes processed files.
- Because configuration is read at module import time, tests or callers that change environment variables after import may need to reload the module for changes to take effect.

## Error Handling

Each processing step logs a contextual error message and re-raises the original exception.

Common failure cases include:
- Input directory does not exist or cannot be listed.
- Input file cannot be opened or read.
- File contents are not valid JSON.
- Parsed JSON does not contain `lineItems` as a list.
- A `lineItems` element is not an object.
- Processed file cannot be deleted when deletion is enabled.

## Usage Example

### Example input file

Create `./input/invoice.json`:

```json
{
  "invoiceId": "INV-1001",
  "customerName": "Acme Corp",
  "invoiceTotal": 125.50,
  "currency": "USD",
  "lineItems": [
    {"sku": "ABC", "qty": 2, "unitPrice": 25.00},
    {"sku": "XYZ", "qty": 3, "unitPrice": 25.17}
  ]
}
```

### Run with defaults

```bash
python JsonToXml_demo.py
```

### Run with custom configuration

```bash
INPUT_DIRECTORY=./input \
INPUT_FILE_FILTER='*.json' \
DELETE_AFTER_READ=false \
python JsonToXml_demo.py
```

### Example output

```xml
<Invoice><InvoiceId>INV-1001</InvoiceId><Customer>Acme Corp</Customer><Total currency="USD">125.5</Total><Lines><Line sku="ABC" qty="2" unitPrice="25.0" /><Line sku="XYZ" qty="3" unitPrice="25.17" /></Lines></Invoice>
```

## Entry Point

When executed as a script, the module runs:

```python
if __name__ == "__main__":
    JsonToXml_demo()
```

This makes the module usable both as an importable utility and as a standalone command-line job.