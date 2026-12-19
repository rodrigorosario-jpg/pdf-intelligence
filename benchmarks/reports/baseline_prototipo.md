# Benchmark: baseline_prototipo

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 16 | 1.0 | 0.0223 | 0.0436 | 0.0223 | 0.9777 | 0.0 | 0.0 | 0.0 | 0.0 | 0.519 |
| holdout | 10 | 10 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.493 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0476 | 1.0 | 2.944 |
| **total** | 29 | 26 | 1.0 | 0.0864 | 0.1591 | 0.0864 | 0.9136 | 0.0 | 0.0 | 0.0413 | 0.5 | 0.594 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mixed_page | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.47 |
| native_list_two_columns | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.735 |
| native_table | 6 | 6 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.48 |
| native_table_multipage | 2 | 0 | 1.0 | 0.0769 | 0.1428 | 0.0769 | 0.9231 | 0.0 | 0.0 | 0.0 | 0.0 | 0.522 |
| native_table_rotated | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.495 |
| native_table_side_by_side | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.516 |
| native_table_unknown_terms | 4 | 4 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.518 |
| native_table_wide | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.53 |
| native_table_with_images | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.492 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0476 | 1.0 | 2.944 |
| scanned_low_quality | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.443 |
| scanned_table | 2 | 2 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.458 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 15 | 14 | 1.0 | 0.1353 | 0.2384 | 0.1353 | 0.8647 | 0.0 | 0.0 | 0.0476 | 1.0 | 0.687 |
| low | 4 | 4 | None | 0.0 | 0.0 | 0.0 | 1.0 | None | None | None | None | 0.473 |
| medium | 10 | 8 | 1.0 | 0.0312 | 0.0605 | 0.0312 | 0.9688 | 0.0 | 0.0 | 0.0 | 0.0 | 0.502 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 0 | 0 | 0 | 0 | 0 | 0.849 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_cards_2 | 24 | 0 | 0 | 0 | 0 | 0 | 0.621 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_extra_numeric_1 | 31 | 0 | 0 | 0 | 0 | 0 | 0.45 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_extra_numeric_2 | 20 | 0 | 0 | 0 | 0 | 0 | 0.538 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_grid_grades_1 | 100 | 4 | 4 | 4 | 0 | 0 | 0.542 |  |
| dev_grid_grades_2 | 108 | 12 | 12 | 12 | 0 | 0 | 0.502 |  |
| dev_ref_valor_1 | 35 | 0 | 0 | 0 | 0 | 0 | 0.451 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_ref_valor_2 | 24 | 0 | 0 | 0 | 0 | 0 | 0.533 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_rotated_1 | 35 | 0 | 0 | 0 | 0 | 0 | 0.525 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_rotated_2 | 24 | 0 | 0 | 0 | 0 | 0 | 0.465 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_ruled_rs_1 | 25 | 0 | 0 | 0 | 0 | 0 | 0.431 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_ruled_rs_2 | 27 | 0 | 0 | 0 | 0 | 0 | 0.477 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_scanned_1 | 35 | 0 | 0 | 0 | 0 | 0 | 0.498 | RuntimeError: ValueError: max() iterable argument is empty |
| dev_scanned_2 | 24 | 0 | 0 | 0 | 0 | 0 | 0.418 | RuntimeError: ValueError: max() iterable argument is empty |
| dev_side_by_side_1 | 31 | 0 | 0 | 0 | 0 | 0 | 0.518 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_side_by_side_2 | 20 | 0 | 0 | 0 | 0 | 0 | 0.513 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_us_format_1 | 66 | 0 | 0 | 0 | 0 | 0 | 0.477 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| dev_us_format_2 | 69 | 0 | 0 | 0 | 0 | 0 | 0.534 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_graphics_1 | 8 | 0 | 0 | 0 | 0 | 0 | 0.498 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_graphics_2 | 8 | 0 | 0 | 0 | 0 | 0 | 0.487 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_low_quality_scan_1 | 100 | 0 | 0 | 0 | 0 | 0 | 0.482 | RuntimeError: ValueError: max() iterable argument is empty |
| holdout_low_quality_scan_2 | 108 | 0 | 0 | 0 | 0 | 0 | 0.403 | RuntimeError: ValueError: max() iterable argument is empty |
| holdout_mixed_1 | 25 | 0 | 0 | 0 | 0 | 0 | 0.517 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_mixed_2 | 27 | 0 | 0 | 0 | 0 | 0 | 0.423 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_two_line_header_1 | 120 | 0 | 0 | 0 | 0 | 0 | 0.509 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_two_line_header_2 | 120 | 0 | 0 | 0 | 0 | 0 | 0.552 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_variation_rows_1 | 30 | 0 | 0 | 0 | 0 | 0 | 0.521 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| holdout_variation_rows_2 | 30 | 0 | 0 | 0 | 0 | 0 | 0.54 | RuntimeError: TypeError: expected <class 'openpyxl.worksheet.cell_range.MultiCel |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.944 |  |
