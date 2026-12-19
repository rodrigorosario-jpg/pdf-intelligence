# Benchmark: after_holdout_fixes

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0028 | 1.0 | 0.303 |
| holdout | 10 | 0 | 0.9792 | 0.9792 | 0.9792 | 0.9722 | 0.0208 | 0.0278 | 0.0208 | 0.0208 | 1.0 | 1.761 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.311 |
| **total** | 29 | 0 | 0.9914 | 0.9914 | 0.9914 | 0.9886 | 0.0086 | 0.0114 | 0.0086 | 0.0121 | 1.0 | 0.875 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mixed_page | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 2.067 |
| native_list_two_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.267 |
| native_table | 6 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.065 |
| native_table_multipage | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0096 | 1.0 | 0.101 |
| native_table_rotated | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.067 |
| native_table_side_by_side | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.069 |
| native_table_unknown_terms | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.063 |
| native_table_wide | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0083 | 1.0 | 0.086 |
| native_table_with_images | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.033 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.311 |
| scanned_low_quality | 2 | 0 | 0.9423 | 0.9423 | 0.9423 | 0.9231 | 0.0577 | 0.0769 | 0.0577 | 0.0481 | 1.0 | 6.578 |
| scanned_table | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 1.95 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 15 | 0 | 0.9845 | 0.9845 | 0.9845 | 0.9794 | 0.0155 | 0.0206 | 0.0155 | 0.0193 | 1.0 | 1.376 |
| low | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.067 |
| medium | 10 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0039 | 1.0 | 0.448 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 21 | 21 | 0 | 0 | 0.464 |  |
| dev_cards_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.069 |  |
| dev_extra_numeric_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.068 |  |
| dev_extra_numeric_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.056 |  |
| dev_grid_grades_1 | 100 | 100 | 100 | 100 | 0 | 0 | 0.098 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.103 |  |
| dev_ref_valor_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.074 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.052 |  |
| dev_rotated_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.076 |  |
| dev_rotated_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.057 |  |
| dev_ruled_rs_1 | 25 | 25 | 25 | 25 | 0 | 0 | 0.07 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.072 |  |
| dev_scanned_1 | 35 | 35 | 35 | 35 | 0 | 0 | 2.14 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.761 |  |
| dev_side_by_side_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.088 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.051 |  |
| dev_us_format_1 | 66 | 66 | 66 | 66 | 0 | 0 | 0.08 |  |
| dev_us_format_2 | 69 | 69 | 69 | 69 | 0 | 0 | 0.083 |  |
| holdout_graphics_1 | 8 | 8 | 8 | 8 | 0 | 0 | 0.033 |  |
| holdout_graphics_2 | 8 | 8 | 8 | 8 | 0 | 0 | 0.033 |  |
| holdout_low_quality_scan_1 | 100 | 100 | 92 | 89 | 8 | 8 | 6.445 |  |
| holdout_low_quality_scan_2 | 108 | 108 | 104 | 103 | 4 | 4 | 6.71 |  |
| holdout_mixed_1 | 25 | 25 | 25 | 25 | 0 | 0 | 2.011 |  |
| holdout_mixed_2 | 27 | 27 | 27 | 27 | 0 | 0 | 2.122 |  |
| holdout_two_line_header_1 | 120 | 120 | 120 | 120 | 0 | 0 | 0.081 |  |
| holdout_two_line_header_2 | 120 | 120 | 120 | 120 | 0 | 0 | 0.091 |  |
| holdout_variation_rows_1 | 30 | 30 | 30 | 30 | 0 | 0 | 0.041 |  |
| holdout_variation_rows_2 | 30 | 30 | 30 | 30 | 0 | 0 | 0.047 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.311 |  |
