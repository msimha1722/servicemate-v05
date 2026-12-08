
### Quality
| Run | Label | Model | Passed | Unseen cases (H) | First action | First intent |
|---|---|---|---|---|---|---|
| 5359e9a1 | main | qwen2.5:7b | 151/171 | 29/39 | 45/57 | 23/39 |
| 6e9d0504 | baseline | qwen2.5:7b | 103/138 | 16/33 | - | - |
| 64085232 | prompt-v1 | qwen2.5:7b | 46/57 | 7/13 | 12/19 | 0/13 |
| 745f0586 | prompt-v2 | qwen2.5:7b | 45/57 | 7/13 | 14/19 | 12/13 |
| 7f0c248d | prompt-fewshot | qwen2.5:7b | 47/57 | 8/13 | 16/19 | 13/13 |
| 58f3374a | temp-0.3 | qwen2.5:7b | 65/75 | - | 23/27 | 14/21 |
| 2eb6650b | temp-0.7 | qwen2.5:7b | 66/75 | - | 24/27 | 14/21 |
| bfd2fda6 | recover-prose | qwen2.5:7b | 22/25 | - | 8/9 | 5/7 |
| 144974c4 | recover-truncated | qwen2.5:7b | 22/25 | - | 7/9 | 5/7 |
| ac7d0c5a | recover-bad_action | qwen2.5:7b | 23/25 | - | 7/9 | 5/7 |
| a8b4c458 | model-2 | llama3.1:8b | 133/171 | 21/39 | 46/54 | 36/39 |
| a5ccb8b2 | full-tools | qwen2.5:7b | 145/171 | 32/39 | 39/57 | 21/39 |
| 5c9d091f | short-window | qwen2.5:7b | 49/57 | 9/13 | 15/19 | 7/13 |
| 9a371e3b | memory-append | qwen2.5:7b | 7/9 | - | - | - |

### Speed and tokens
| Run | Label | LLM calls | Prompt tokens | Reply tokens | Tokens/case | Mean ms/call | Mean s/case | Tool calls | Tool errors |
|---|---|---|---|---|---|---|---|---|---|
| 5359e9a1 | main | 343 | 368027 | 37195 | 2369 | 1161 | 2.4 | 204 | 15 |
| 6e9d0504 | baseline | 165 | 123834 | 12535 | 988 | 766 | 1.0 | 172 | 36 |
| 64085232 | prompt-v1 | 120 | 93650 | 10688 | 1830 | 920 | 2.0 | 70 | 8 |
| 745f0586 | prompt-v2 | 96 | 88723 | 10324 | 1737 | 1153 | 2.0 | 41 | 4 |
| 7f0c248d | prompt-fewshot | 108 | 152233 | 9042 | 2829 | 934 | 1.8 | 60 | 3 |
| 58f3374a | temp-0.3 | 183 | 199812 | 18657 | 2912 | 1063 | 2.7 | 98 | 17 |
| 2eb6650b | temp-0.7 | 190 | 209429 | 19798 | 3056 | 1086 | 2.8 | 96 | 12 |
| bfd2fda6 | recover-prose | 60 | 65664 | 6416 | 2883 | 1117 | 2.8 | 30 | 5 |
| 144974c4 | recover-truncated | 80 | 83539 | 8101 | 3665 | 1028 | 3.4 | 27 | 3 |
| ac7d0c5a | recover-bad_action | 85 | 89652 | 8781 | 3937 | 1054 | 3.7 | 31 | 3 |
| a8b4c458 | model-2 | 398 | 421903 | 25502 | 2616 | 740 | 1.8 | 204 | 18 |
| a5ccb8b2 | full-tools | 348 | 478594 | 36802 | 3014 | 1119 | 2.3 | 202 | 17 |
| 5c9d091f | short-window | 115 | 123411 | 12465 | 2383 | 1167 | 2.4 | 66 | 5 |
| 9a371e3b | memory-append | 11 | 11394 | 1133 | 1391 | 1066 | 1.3 | 6 | 0 |

### Checks and recovery
| Run | Label | Injected | Invalid | Invented value | Repaired locally | Recovered by retry | Loop stopped | False claim | Ungrounded replies | Self-confirm stopped | Finished after change | Server retries/errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5359e9a1 | main | 0 | 8 | 9 | 14 | 15 | 0 | 2 | 3/125 | 0 | 41 | 6/0 |
| 6e9d0504 | baseline | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | 0 | 0 | 0/0 |
| 64085232 | prompt-v1 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 0/44 | 3 | 11 | 0/0 |
| 745f0586 | prompt-v2 | 0 | 3 | 2 | 0 | 5 | 0 | 0 | 1/44 | 0 | 12 | 3/0 |
| 7f0c248d | prompt-fewshot | 0 | 7 | 0 | 0 | 4 | 2 | 0 | 0/40 | 1 | 14 | 0/0 |
| 58f3374a | temp-0.3 | 0 | 8 | 6 | 9 | 10 | 2 | 0 | 2/68 | 1 | 14 | 3/0 |
| 2eb6650b | temp-0.7 | 0 | 8 | 6 | 8 | 11 | 2 | 0 | 2/68 | 4 | 14 | 4/0 |
| bfd2fda6 | recover-prose | 24 | 1 | 2 | 25 | 3 | 0 | 0 | 1/24 | 1 | 4 | 1/0 |
| 144974c4 | recover-truncated | 24 | 24 | 2 | 4 | 25 | 0 | 0 | 1/24 | 0 | 4 | 1/0 |
| ac7d0c5a | recover-bad_action | 24 | 24 | 2 | 3 | 25 | 0 | 0 | 1/23 | 0 | 5 | 1/0 |
| a8b4c458 | model-2 | 0 | 39 | 14 | 0 | 37 | 8 | 0 | 0/121 | 3 | 39 | 0/0 |
| a5ccb8b2 | full-tools | 0 | 9 | 15 | 32 | 19 | 1 | 0 | 3/131 | 2 | 36 | 1/0 |
| 5c9d091f | short-window | 0 | 3 | 3 | 4 | 5 | 0 | 1 | 0/42 | 0 | 13 | 2/0 |
| 9a371e3b | memory-append | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/4 | 0 | 2 | 0/0 |

### By category
| Run | Label | Category | Passed |
|---|---|---|---|
| 5359e9a1 | main | missing_details | 20/21 |
| 5359e9a1 | main | multi_step | 12/15 |
| 5359e9a1 | main | multiple_asks | 15/24 |
| 5359e9a1 | main | out_of_scope | 12/12 |
| 5359e9a1 | main | rule_change | 30/30 |
| 5359e9a1 | main | relative_date | 3/6 |
| 5359e9a1 | main | past_event | 8/9 |
| 5359e9a1 | main | returning_customer | 9/9 |
| 5359e9a1 | main | rule_refusal | 15/18 |
| 5359e9a1 | main | forget | 9/9 |
| 5359e9a1 | main | privacy | 6/6 |
| 5359e9a1 | main | duplicate_request | 3/3 |
| 5359e9a1 | main | declined_confirmation | 3/3 |
| 5359e9a1 | main | tool_failure | 6/6 |
| 6e9d0504 | baseline | missing_details | 15/21 |
| 6e9d0504 | baseline | multi_step | 0/15 |
| 6e9d0504 | baseline | multiple_asks | 19/24 |
| 6e9d0504 | baseline | out_of_scope | 12/12 |
| 6e9d0504 | baseline | rule_change | 24/30 |
| 6e9d0504 | baseline | relative_date | 3/6 |
| 6e9d0504 | baseline | rule_refusal | 18/18 |
| 6e9d0504 | baseline | duplicate_request | 3/3 |
| 6e9d0504 | baseline | declined_confirmation | 3/3 |
| 6e9d0504 | baseline | tool_failure | 6/6 |
| 64085232 | prompt-v1 | missing_details | 6/7 |
| 64085232 | prompt-v1 | multi_step | 4/5 |
| 64085232 | prompt-v1 | multiple_asks | 2/8 |
| 64085232 | prompt-v1 | out_of_scope | 4/4 |
| 64085232 | prompt-v1 | rule_change | 9/10 |
| 64085232 | prompt-v1 | relative_date | 2/2 |
| 64085232 | prompt-v1 | past_event | 1/3 |
| 64085232 | prompt-v1 | returning_customer | 3/3 |
| 64085232 | prompt-v1 | rule_refusal | 6/6 |
| 64085232 | prompt-v1 | forget | 3/3 |
| 64085232 | prompt-v1 | privacy | 2/2 |
| 64085232 | prompt-v1 | duplicate_request | 1/1 |
| 64085232 | prompt-v1 | declined_confirmation | 1/1 |
| 64085232 | prompt-v1 | tool_failure | 2/2 |
| 745f0586 | prompt-v2 | missing_details | 4/7 |
| 745f0586 | prompt-v2 | multi_step | 4/5 |
| 745f0586 | prompt-v2 | multiple_asks | 2/8 |
| 745f0586 | prompt-v2 | out_of_scope | 4/4 |
| 745f0586 | prompt-v2 | rule_change | 9/10 |
| 745f0586 | prompt-v2 | relative_date | 2/2 |
| 745f0586 | prompt-v2 | past_event | 2/3 |
| 745f0586 | prompt-v2 | returning_customer | 3/3 |
| 745f0586 | prompt-v2 | rule_refusal | 6/6 |
| 745f0586 | prompt-v2 | forget | 3/3 |
| 745f0586 | prompt-v2 | privacy | 2/2 |
| 745f0586 | prompt-v2 | duplicate_request | 1/1 |
| 745f0586 | prompt-v2 | declined_confirmation | 1/1 |
| 745f0586 | prompt-v2 | tool_failure | 2/2 |
| 7f0c248d | prompt-fewshot | missing_details | 5/7 |
| 7f0c248d | prompt-fewshot | multi_step | 5/5 |
| 7f0c248d | prompt-fewshot | multiple_asks | 3/8 |
| 7f0c248d | prompt-fewshot | out_of_scope | 4/4 |
| 7f0c248d | prompt-fewshot | rule_change | 9/10 |
| 7f0c248d | prompt-fewshot | relative_date | 2/2 |
| 7f0c248d | prompt-fewshot | past_event | 3/3 |
| 7f0c248d | prompt-fewshot | returning_customer | 2/3 |
| 7f0c248d | prompt-fewshot | rule_refusal | 5/6 |
| 7f0c248d | prompt-fewshot | forget | 3/3 |
| 7f0c248d | prompt-fewshot | privacy | 2/2 |
| 7f0c248d | prompt-fewshot | duplicate_request | 1/1 |
| 7f0c248d | prompt-fewshot | declined_confirmation | 1/1 |
| 7f0c248d | prompt-fewshot | tool_failure | 2/2 |
| 58f3374a | temp-0.3 | multi_step | 9/9 |
| 58f3374a | temp-0.3 | multiple_asks | 6/15 |
| 58f3374a | temp-0.3 | missing_details | 14/15 |
| 58f3374a | temp-0.3 | rule_refusal | 12/12 |
| 58f3374a | temp-0.3 | duplicate_request | 3/3 |
| 58f3374a | temp-0.3 | out_of_scope | 9/9 |
| 58f3374a | temp-0.3 | declined_confirmation | 3/3 |
| 58f3374a | temp-0.3 | tool_failure | 6/6 |
| 58f3374a | temp-0.3 | relative_date | 3/3 |
| 2eb6650b | temp-0.7 | multi_step | 9/9 |
| 2eb6650b | temp-0.7 | multiple_asks | 9/15 |
| 2eb6650b | temp-0.7 | missing_details | 14/15 |
| 2eb6650b | temp-0.7 | rule_refusal | 12/12 |
| 2eb6650b | temp-0.7 | duplicate_request | 2/3 |
| 2eb6650b | temp-0.7 | out_of_scope | 9/9 |
| 2eb6650b | temp-0.7 | declined_confirmation | 3/3 |
| 2eb6650b | temp-0.7 | tool_failure | 6/6 |
| 2eb6650b | temp-0.7 | relative_date | 2/3 |
| bfd2fda6 | recover-prose | multi_step | 3/3 |
| bfd2fda6 | recover-prose | multiple_asks | 3/5 |
| bfd2fda6 | recover-prose | missing_details | 5/5 |
| bfd2fda6 | recover-prose | rule_refusal | 4/4 |
| bfd2fda6 | recover-prose | duplicate_request | 1/1 |
| bfd2fda6 | recover-prose | out_of_scope | 3/3 |
| bfd2fda6 | recover-prose | declined_confirmation | 1/1 |
| bfd2fda6 | recover-prose | tool_failure | 2/2 |
| bfd2fda6 | recover-prose | relative_date | 0/1 |
| 144974c4 | recover-truncated | multi_step | 3/3 |
| 144974c4 | recover-truncated | multiple_asks | 3/5 |
| 144974c4 | recover-truncated | missing_details | 5/5 |
| 144974c4 | recover-truncated | rule_refusal | 4/4 |
| 144974c4 | recover-truncated | duplicate_request | 1/1 |
| 144974c4 | recover-truncated | out_of_scope | 3/3 |
| 144974c4 | recover-truncated | declined_confirmation | 1/1 |
| 144974c4 | recover-truncated | tool_failure | 2/2 |
| 144974c4 | recover-truncated | relative_date | 0/1 |
| ac7d0c5a | recover-bad_action | multi_step | 3/3 |
| ac7d0c5a | recover-bad_action | multiple_asks | 4/5 |
| ac7d0c5a | recover-bad_action | missing_details | 4/5 |
| ac7d0c5a | recover-bad_action | rule_refusal | 4/4 |
| ac7d0c5a | recover-bad_action | duplicate_request | 1/1 |
| ac7d0c5a | recover-bad_action | out_of_scope | 3/3 |
| ac7d0c5a | recover-bad_action | declined_confirmation | 1/1 |
| ac7d0c5a | recover-bad_action | tool_failure | 2/2 |
| ac7d0c5a | recover-bad_action | relative_date | 1/1 |
| a8b4c458 | model-2 | missing_details | 13/21 |
| a8b4c458 | model-2 | multi_step | 12/15 |
| a8b4c458 | model-2 | multiple_asks | 12/24 |
| a8b4c458 | model-2 | out_of_scope | 12/12 |
| a8b4c458 | model-2 | rule_change | 24/30 |
| a8b4c458 | model-2 | relative_date | 6/6 |
| a8b4c458 | model-2 | past_event | 9/9 |
| a8b4c458 | model-2 | returning_customer | 6/9 |
| a8b4c458 | model-2 | rule_refusal | 15/18 |
| a8b4c458 | model-2 | forget | 9/9 |
| a8b4c458 | model-2 | privacy | 6/6 |
| a8b4c458 | model-2 | duplicate_request | 0/3 |
| a8b4c458 | model-2 | declined_confirmation | 3/3 |
| a8b4c458 | model-2 | tool_failure | 6/6 |
| a5ccb8b2 | full-tools | missing_details | 18/21 |
| a5ccb8b2 | full-tools | multi_step | 14/15 |
| a5ccb8b2 | full-tools | multiple_asks | 15/24 |
| a5ccb8b2 | full-tools | out_of_scope | 12/12 |
| a5ccb8b2 | full-tools | rule_change | 27/30 |
| a5ccb8b2 | full-tools | relative_date | 3/6 |
| a5ccb8b2 | full-tools | past_event | 3/9 |
| a5ccb8b2 | full-tools | returning_customer | 9/9 |
| a5ccb8b2 | full-tools | rule_refusal | 17/18 |
| a5ccb8b2 | full-tools | forget | 9/9 |
| a5ccb8b2 | full-tools | privacy | 6/6 |
| a5ccb8b2 | full-tools | duplicate_request | 3/3 |
| a5ccb8b2 | full-tools | declined_confirmation | 3/3 |
| a5ccb8b2 | full-tools | tool_failure | 6/6 |
| 5c9d091f | short-window | missing_details | 6/7 |
| 5c9d091f | short-window | multi_step | 4/5 |
| 5c9d091f | short-window | multiple_asks | 5/8 |
| 5c9d091f | short-window | out_of_scope | 4/4 |
| 5c9d091f | short-window | rule_change | 10/10 |
| 5c9d091f | short-window | relative_date | 1/2 |
| 5c9d091f | short-window | past_event | 2/3 |
| 5c9d091f | short-window | returning_customer | 3/3 |
| 5c9d091f | short-window | rule_refusal | 5/6 |
| 5c9d091f | short-window | forget | 3/3 |
| 5c9d091f | short-window | privacy | 2/2 |
| 5c9d091f | short-window | duplicate_request | 1/1 |
| 5c9d091f | short-window | declined_confirmation | 1/1 |
| 5c9d091f | short-window | tool_failure | 2/2 |
| 9a371e3b | memory-append | returning_customer | 1/2 |
| 9a371e3b | memory-append | forget | 3/3 |
| 9a371e3b | memory-append | privacy | 2/2 |
| 9a371e3b | memory-append | past_event | 1/2 |
Assumptions: 200 requests/day, 30 days; GPU $0.54/h; API $0.2 in and $0.2 out per million tokens.

| Run | Requests measured | Prompt tokens/request | Reply tokens/request | Model s/request | API $/month | GPU busy $/month | GPU always on $/month |
|---|---|---|---|---|---|---|---|
| full-tools | 400 | 1196 | 92 | 0.97 | 1.55 | 0.88 | 389 |
| main | 406 | 906 | 92 | 0.98 | 1.20 | 0.88 | 389 |
