# Benchmark: final

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0056 | 1.0 | 0.294 |
| holdout | 10 | 0 | 0.9792 | 0.9792 | 0.9792 | 0.9722 | 0.0208 | 0.0278 | 0.0 | 0.0833 | 1.0 | 1.841 |
| holdout2 | 8 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.825 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0381 | 1.0 | 2.339 |
| **total** | 37 | 0 | 0.993 | 0.993 | 0.993 | 0.9906 | 0.007 | 0.0094 | 0.0 | 0.0328 | 1.0 | 0.882 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mixed_page | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0385 | None | 1.974 |
| native_list_english | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.057 |
| native_list_two_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.259 |
| native_table | 6 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.068 |
| native_table_multipage | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0096 | 1.0 | 0.092 |
| native_table_no_codes | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.055 |
| native_table_rotated | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.078 |
| native_table_side_by_side | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.062 |
| native_table_three_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.059 |
| native_table_unknown_terms | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.066 |
| native_table_wide | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0083 | 1.0 | 0.096 |
| native_table_with_images | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.036 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0381 | 1.0 | 2.339 |
| scanned_low_quality | 2 | 0 | 0.9423 | 0.9423 | 0.9423 | 0.9231 | 0.0577 | 0.0769 | 0.0 | 0.2115 | 1.0 | 7.039 |
| scanned_table | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0339 | None | 1.875 |
| scanned_table_no_codes | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 3.127 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 17 | 0 | 0.9862 | 0.9862 | 0.9862 | 0.9817 | 0.0138 | 0.0183 | 0.0 | 0.0596 | 1.0 | 1.628 |
| low | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.07 |
| medium | 16 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0055 | 1.0 | 0.292 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 21 | 21 | 0 | 0 | 0.45 |  |
| dev_cards_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.068 |  |
| dev_extra_numeric_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.078 |  |
| dev_extra_numeric_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.051 |  |
| dev_grid_grades_1 | 100 | 100 | 100 | 100 | 0 | 0 | 0.087 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.098 |  |
| dev_ref_valor_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.067 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.059 |  |
| dev_rotated_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.089 |  |
| dev_rotated_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.067 |  |
| dev_ruled_rs_1 | 25 | 25 | 25 | 25 | 0 | 0 | 0.069 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.083 |  |
| dev_scanned_1 | 35 | 35 | 35 | 35 | 0 | 0 | 2.039 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.71 |  |
| dev_side_by_side_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.083 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.041 |  |
| dev_us_format_1 | 66 | 66 | 66 | 66 | 0 | 0 | 0.063 |  |
| dev_us_format_2 | 69 | 69 | 69 | 69 | 0 | 0 | 0.082 |  |
| holdout2_en_catalog_3 | 30 | 30 | 30 | 30 | 0 | 0 | 0.061 |  |
| holdout2_en_catalog_4 | 30 | 30 | 30 | 30 | 0 | 0 | 0.053 |  |
| holdout2_scanned_wide_no_codes_3 | 48 | 48 | 48 | 48 | 0 | 0 | 3.068 |  |
| holdout2_scanned_wide_no_codes_4 | 48 | 48 | 48 | 48 | 0 | 0 | 3.185 |  |
| holdout2_three_columns_3 | 27 | 27 | 27 | 27 | 0 | 0 | 0.062 |  |
| holdout2_three_columns_4 | 27 | 27 | 27 | 27 | 0 | 0 | 0.057 |  |
| holdout2_wide_no_codes_3 | 48 | 48 | 48 | 48 | 0 | 0 | 0.056 |  |
| holdout2_wide_no_codes_4 | 48 | 48 | 48 | 48 | 0 | 0 | 0.054 |  |
| holdout_graphics_1 | 8 | 8 | 8 | 8 | 0 | 0 | 0.037 |  |
| holdout_graphics_2 | 8 | 8 | 8 | 8 | 0 | 0 | 0.034 |  |
| holdout_low_quality_scan_1 | 100 | 100 | 92 | 89 | 8 | 0 | 6.652 |  |
| holdout_low_quality_scan_2 | 108 | 108 | 104 | 103 | 4 | 0 | 7.426 |  |
| holdout_mixed_1 | 25 | 25 | 25 | 25 | 0 | 0 | 1.995 |  |
| holdout_mixed_2 | 27 | 27 | 27 | 27 | 0 | 0 | 1.952 |  |
| holdout_two_line_header_1 | 120 | 120 | 120 | 120 | 0 | 0 | 0.104 |  |
| holdout_two_line_header_2 | 120 | 120 | 120 | 120 | 0 | 0 | 0.088 |  |
| holdout_variation_rows_1 | 30 | 30 | 30 | 30 | 0 | 0 | 0.059 |  |
| holdout_variation_rows_2 | 30 | 30 | 30 | 30 | 0 | 0 | 0.059 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.339 |  |
