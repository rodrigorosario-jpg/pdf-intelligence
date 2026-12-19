# Benchmark: baseline_holdout2

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout2 | 8 | 8 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.604 |
| **total** | 8 | 8 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.604 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native_list_english | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.553 |
| native_table_no_codes | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.583 |
| native_table_three_columns | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.705 |
| scanned_table_no_codes | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.576 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.576 |
| medium | 6 | 6 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.614 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| holdout2_en_catalog_3 | 30 | 0 | 0 | 0 | 0 | 0 | 0.625 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout2_en_catalog_4 | 30 | 0 | 0 | 0 | 0 | 0 | 0.482 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout2_scanned_wide_no_codes_3 | 48 | 0 | 0 | 0 | 0 | 0 | 0.54 | RuntimeError: ValueError: max() iterable argument is empty |
| holdout2_scanned_wide_no_codes_4 | 48 | 0 | 0 | 0 | 0 | 0 | 0.611 | RuntimeError: ValueError: max() iterable argument is empty |
| holdout2_three_columns_3 | 27 | 0 | 0 | 0 | 0 | 0 | 0.596 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout2_three_columns_4 | 27 | 0 | 0 | 0 | 0 | 0 | 0.814 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout2_wide_no_codes_3 | 48 | 0 | 0 | 0 | 0 | 0 | 0.57 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout2_wide_no_codes_4 | 48 | 0 | 0 | 0 | 0 | 0 | 0.597 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
