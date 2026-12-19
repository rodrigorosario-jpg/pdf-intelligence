# Benchmark: comparativo_29_docs

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0056 | 1.0 | 0.299 |
| holdout | 10 | 0 | 0.9792 | 0.9792 | 0.9792 | 0.9722 | 0.0208 | 0.0278 | 0.0 | 0.0833 | 1.0 | 1.804 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0381 | 1.0 | 2.429 |
| **total** | 29 | 0 | 0.9914 | 0.9914 | 0.9914 | 0.9886 | 0.0086 | 0.0114 | 0.0 | 0.04 | 1.0 | 0.891 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mixed_page | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0385 | None | 2.222 |
| native_list_two_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.29 |
| native_table | 6 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.074 |
| native_table_multipage | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0096 | 1.0 | 0.106 |
| native_table_rotated | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.076 |
| native_table_side_by_side | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.066 |
| native_table_unknown_terms | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.056 |
| native_table_wide | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0083 | 1.0 | 0.106 |
| native_table_with_images | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.035 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0381 | 1.0 | 2.429 |
| scanned_low_quality | 2 | 0 | 0.9423 | 0.9423 | 0.9423 | 0.9231 | 0.0577 | 0.0769 | 0.0 | 0.2115 | 1.0 | 6.614 |
| scanned_table | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0339 | None | 1.857 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 15 | 0 | 0.9845 | 0.9845 | 0.9845 | 0.9794 | 0.0155 | 0.0206 | 0.0 | 0.067 | 1.0 | 1.417 |
| low | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.068 |
| medium | 10 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0078 | 1.0 | 0.433 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 21 | 21 | 0 | 0 | 0.507 |  |
| dev_cards_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.073 |  |
| dev_extra_numeric_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.082 |  |
| dev_extra_numeric_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.093 |  |
| dev_grid_grades_1 | 100 | 100 | 100 | 100 | 0 | 0 | 0.108 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.105 |  |
| dev_ref_valor_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.079 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.059 |  |
| dev_rotated_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.088 |  |
| dev_rotated_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.065 |  |
| dev_ruled_rs_1 | 25 | 25 | 25 | 25 | 0 | 0 | 0.073 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.06 |  |
| dev_scanned_1 | 35 | 35 | 35 | 35 | 0 | 0 | 1.908 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.805 |  |
| dev_side_by_side_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.085 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.047 |  |
| dev_us_format_1 | 66 | 66 | 66 | 66 | 0 | 0 | 0.075 |  |
| dev_us_format_2 | 69 | 69 | 69 | 69 | 0 | 0 | 0.066 |  |
| holdout_graphics_1 | 8 | 8 | 8 | 8 | 0 | 0 | 0.033 |  |
| holdout_graphics_2 | 8 | 8 | 8 | 8 | 0 | 0 | 0.036 |  |
| holdout_low_quality_scan_1 | 100 | 100 | 92 | 89 | 8 | 0 | 6.293 |  |
| holdout_low_quality_scan_2 | 108 | 108 | 104 | 103 | 4 | 0 | 6.936 |  |
| holdout_mixed_1 | 25 | 25 | 25 | 25 | 0 | 0 | 2.056 |  |
| holdout_mixed_2 | 27 | 27 | 27 | 27 | 0 | 0 | 2.388 |  |
| holdout_two_line_header_1 | 120 | 120 | 120 | 120 | 0 | 0 | 0.102 |  |
| holdout_two_line_header_2 | 120 | 120 | 120 | 120 | 0 | 0 | 0.111 |  |
| holdout_variation_rows_1 | 30 | 30 | 30 | 30 | 0 | 0 | 0.043 |  |
| holdout_variation_rows_2 | 30 | 30 | 30 | 30 | 0 | 0 | 0.041 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.429 |  |
