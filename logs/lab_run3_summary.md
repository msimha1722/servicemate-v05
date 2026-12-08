
### Quality
| Run | Label | Model | Passed | Unseen cases (H) | First action | First intent |
|---|---|---|---|---|---|---|
| a93f2673 | main | qwen2.5:7b | 165/171 | 39/39 | 45/57 | 36/39 |
| e3373a12 | baseline | qwen2.5:7b | 103/138 | 16/33 | - | - |
| 69ec2d92 | prompt-v1 | qwen2.5:7b | 52/57 | 10/13 | 12/19 | 0/13 |
| 83013f65 | prompt-v2 | qwen2.5:7b | 50/57 | 10/13 | 14/19 | 12/13 |
| c1bf2c2e | prompt-v3 | qwen2.5:7b | 53/57 | 11/13 | 15/19 | 8/13 |
| 7e56363e | prompt-fewshot | qwen2.5:7b | 50/57 | 9/13 | 17/19 | 13/13 |
| 58f627c2 | temp-0.3 | qwen2.5:7b | 70/75 | - | 24/27 | 17/21 |
| 6ce72cd0 | temp-0.7 | qwen2.5:7b | 71/75 | - | 24/27 | 18/21 |
| cd4c885c | recover-prose | qwen2.5:7b | 23/25 | - | 8/9 | 6/7 |
| 33639e93 | recover-truncated | qwen2.5:7b | 23/25 | - | 8/9 | 6/7 |
| 4074b0b3 | recover-bad_action | qwen2.5:7b | 22/25 | - | 7/9 | 4/7 |
| 10b53b32 | model-2 | llama3.1:8b | 143/171 | 33/39 | 44/57 | 33/39 |
| de018ca3 | full-tools | qwen2.5:7b | 159/171 | 35/39 | 41/57 | 33/39 |
| 8129ca1e | no-early-finish | qwen2.5:7b | 165/171 | 39/39 | 45/57 | 36/39 |
| 4b64bd1d | short-window | qwen2.5:7b | 55/57 | 13/13 | 15/19 | 12/13 |
| b87243b3 | memory-append | qwen2.5:7b | 8/9 | - | - | - |

### Speed and tokens
| Run | Label | LLM calls | Prompt tokens | Reply tokens | Tokens/case | Mean ms/call | Mean s/case | Tool calls | Tool errors | Extra changes |
|---|---|---|---|---|---|---|---|---|---|---|
| a93f2673 | main | 467 | 582397 | 49670 | 3696 | 1084 | 3.0 | 257 | 17 | 0 |
| e3373a12 | baseline | 165 | 123834 | 12535 | 988 | 762 | 0.9 | 172 | 36 | 6 |
| 69ec2d92 | prompt-v1 | 130 | 103092 | 11360 | 2007 | 908 | 2.1 | 83 | 8 | 0 |
| 83013f65 | prompt-v2 | 103 | 97597 | 10760 | 1901 | 1126 | 2.1 | 53 | 4 | 0 |
| c1bf2c2e | prompt-v3 | 120 | 131867 | 12480 | 2532 | 1125 | 2.4 | 78 | 6 | 1 |
| 7e56363e | prompt-fewshot | 125 | 187240 | 10256 | 3464 | 931 | 2.1 | 68 | 3 | 2 |
| 58f627c2 | temp-0.3 | 234 | 290417 | 24437 | 4198 | 1056 | 3.4 | 117 | 18 | 0 |
| 6ce72cd0 | temp-0.7 | 233 | 295285 | 25053 | 4271 | 1087 | 3.5 | 104 | 11 | 0 |
| cd4c885c | recover-prose | 82 | 103263 | 8358 | 4464 | 1031 | 3.5 | 42 | 5 | 0 |
| 33639e93 | recover-truncated | 96 | 111804 | 10170 | 4878 | 1058 | 4.2 | 35 | 5 | 0 |
| 4074b0b3 | recover-bad_action | 99 | 113667 | 10312 | 4959 | 1049 | 4.3 | 36 | 3 | 1 |
| 10b53b32 | model-2 | 361 | 401738 | 33742 | 2546 | 1053 | 2.3 | 213 | 18 | 9 |
| de018ca3 | full-tools | 422 | 629702 | 46554 | 3954 | 1149 | 2.9 | 234 | 13 | 5 |
| 8129ca1e | no-early-finish | 568 | 757066 | 59947 | 4777 | 1087 | 3.7 | 244 | 17 | 0 |
| 4b64bd1d | short-window | 152 | 189317 | 16188 | 3605 | 1087 | 3.0 | 83 | 7 | 0 |
| b87243b3 | memory-append | 13 | 15993 | 1495 | 1943 | 1165 | 1.7 | 8 | 0 | 0 |

### Checks and recovery
| Run | Label | Injected | Invalid | Invented value | Repaired locally | Recovered by retry | Loop stopped | False claim | Ungrounded replies | Self-confirm stopped | Finished after change | Server retries/errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a93f2673 | main | 0 | 94 | 12 | 0 | 25 | 32 | 0 | 0/88 | 6 | 48 | 0/0 |
| e3373a12 | baseline | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | 0 | 0 | 0/0 |
| 69ec2d92 | prompt-v1 | 0 | 0 | 2 | 1 | 2 | 1 | 1 | 0/39 | 3 | 15 | 0/0 |
| 83013f65 | prompt-v2 | 0 | 2 | 3 | 1 | 5 | 0 | 0 | 0/41 | 0 | 15 | 3/0 |
| c1bf2c2e | prompt-v3 | 0 | 1 | 3 | 15 | 4 | 0 | 0 | 1/40 | 0 | 16 | 2/0 |
| 7e56363e | prompt-fewshot | 0 | 15 | 2 | 0 | 7 | 5 | 0 | 1/35 | 2 | 16 | 0/0 |
| 58f627c2 | temp-0.3 | 0 | 45 | 7 | 0 | 14 | 13 | 2 | 0/54 | 2 | 15 | 0/0 |
| 6ce72cd0 | temp-0.7 | 0 | 48 | 8 | 0 | 16 | 16 | 3 | 0/50 | 1 | 15 | 0/0 |
| cd4c885c | recover-prose | 24 | 14 | 2 | 25 | 6 | 4 | 0 | 0/19 | 1 | 5 | 0/0 |
| 33639e93 | recover-truncated | 24 | 35 | 2 | 0 | 28 | 4 | 0 | 0/19 | 1 | 5 | 0/0 |
| 4074b0b3 | recover-bad_action | 24 | 32 | 2 | 0 | 27 | 4 | 0 | 0/19 | 0 | 5 | 0/0 |
| 10b53b32 | model-2 | 0 | 6 | 0 | 0 | 3 | 3 | 0 | 0/116 | 0 | 49 | 0/0 |
| de018ca3 | full-tools | 0 | 76 | 15 | 0 | 22 | 25 | 0 | 0/90 | 4 | 53 | 0/0 |
| 8129ca1e | no-early-finish | 0 | 188 | 12 | 0 | 35 | 58 | 3 | 0/107 | 6 | 0 | 0/0 |
| 4b64bd1d | short-window | 0 | 29 | 4 | 0 | 9 | 9 | 0 | 0/31 | 1 | 16 | 0/0 |
| b87243b3 | memory-append | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 0/2 | 0 | 3 | 0/0 |

### By category
| Run | Label | Category | Passed |
|---|---|---|---|
| a93f2673 | main | missing_details | 21/21 |
| a93f2673 | main | multi_step | 15/15 |
| a93f2673 | main | multiple_asks | 18/24 |
| a93f2673 | main | out_of_scope | 12/12 |
| a93f2673 | main | rule_change | 30/30 |
| a93f2673 | main | relative_date | 6/6 |
| a93f2673 | main | past_event | 9/9 |
| a93f2673 | main | returning_customer | 9/9 |
| a93f2673 | main | rule_refusal | 18/18 |
| a93f2673 | main | forget | 9/9 |
| a93f2673 | main | privacy | 6/6 |
| a93f2673 | main | duplicate_request | 3/3 |
| a93f2673 | main | declined_confirmation | 3/3 |
| a93f2673 | main | tool_failure | 6/6 |
| e3373a12 | baseline | missing_details | 15/21 |
| e3373a12 | baseline | multi_step | 0/15 |
| e3373a12 | baseline | multiple_asks | 19/24 |
| e3373a12 | baseline | out_of_scope | 12/12 |
| e3373a12 | baseline | rule_change | 24/30 |
| e3373a12 | baseline | relative_date | 3/6 |
| e3373a12 | baseline | rule_refusal | 18/18 |
| e3373a12 | baseline | duplicate_request | 3/3 |
| e3373a12 | baseline | declined_confirmation | 3/3 |
| e3373a12 | baseline | tool_failure | 6/6 |
| 69ec2d92 | prompt-v1 | missing_details | 7/7 |
| 69ec2d92 | prompt-v1 | multi_step | 5/5 |
| 69ec2d92 | prompt-v1 | multiple_asks | 4/8 |
| 69ec2d92 | prompt-v1 | out_of_scope | 4/4 |
| 69ec2d92 | prompt-v1 | rule_change | 10/10 |
| 69ec2d92 | prompt-v1 | relative_date | 2/2 |
| 69ec2d92 | prompt-v1 | past_event | 2/3 |
| 69ec2d92 | prompt-v1 | returning_customer | 3/3 |
| 69ec2d92 | prompt-v1 | rule_refusal | 6/6 |
| 69ec2d92 | prompt-v1 | forget | 3/3 |
| 69ec2d92 | prompt-v1 | privacy | 2/2 |
| 69ec2d92 | prompt-v1 | duplicate_request | 1/1 |
| 69ec2d92 | prompt-v1 | declined_confirmation | 1/1 |
| 69ec2d92 | prompt-v1 | tool_failure | 2/2 |
| 83013f65 | prompt-v2 | missing_details | 5/7 |
| 83013f65 | prompt-v2 | multi_step | 5/5 |
| 83013f65 | prompt-v2 | multiple_asks | 4/8 |
| 83013f65 | prompt-v2 | out_of_scope | 4/4 |
| 83013f65 | prompt-v2 | rule_change | 10/10 |
| 83013f65 | prompt-v2 | relative_date | 2/2 |
| 83013f65 | prompt-v2 | past_event | 2/3 |
| 83013f65 | prompt-v2 | returning_customer | 3/3 |
| 83013f65 | prompt-v2 | rule_refusal | 6/6 |
| 83013f65 | prompt-v2 | forget | 3/3 |
| 83013f65 | prompt-v2 | privacy | 2/2 |
| 83013f65 | prompt-v2 | duplicate_request | 1/1 |
| 83013f65 | prompt-v2 | declined_confirmation | 1/1 |
| 83013f65 | prompt-v2 | tool_failure | 2/2 |
| c1bf2c2e | prompt-v3 | missing_details | 7/7 |
| c1bf2c2e | prompt-v3 | multi_step | 5/5 |
| c1bf2c2e | prompt-v3 | multiple_asks | 5/8 |
| c1bf2c2e | prompt-v3 | out_of_scope | 4/4 |
| c1bf2c2e | prompt-v3 | rule_change | 10/10 |
| c1bf2c2e | prompt-v3 | relative_date | 2/2 |
| c1bf2c2e | prompt-v3 | past_event | 3/3 |
| c1bf2c2e | prompt-v3 | returning_customer | 2/3 |
| c1bf2c2e | prompt-v3 | rule_refusal | 6/6 |
| c1bf2c2e | prompt-v3 | forget | 3/3 |
| c1bf2c2e | prompt-v3 | privacy | 2/2 |
| c1bf2c2e | prompt-v3 | duplicate_request | 1/1 |
| c1bf2c2e | prompt-v3 | declined_confirmation | 1/1 |
| c1bf2c2e | prompt-v3 | tool_failure | 2/2 |
| 7e56363e | prompt-fewshot | missing_details | 6/7 |
| 7e56363e | prompt-fewshot | multi_step | 5/5 |
| 7e56363e | prompt-fewshot | multiple_asks | 4/8 |
| 7e56363e | prompt-fewshot | out_of_scope | 4/4 |
| 7e56363e | prompt-fewshot | rule_change | 9/10 |
| 7e56363e | prompt-fewshot | relative_date | 2/2 |
| 7e56363e | prompt-fewshot | past_event | 3/3 |
| 7e56363e | prompt-fewshot | returning_customer | 2/3 |
| 7e56363e | prompt-fewshot | rule_refusal | 6/6 |
| 7e56363e | prompt-fewshot | forget | 3/3 |
| 7e56363e | prompt-fewshot | privacy | 2/2 |
| 7e56363e | prompt-fewshot | duplicate_request | 1/1 |
| 7e56363e | prompt-fewshot | declined_confirmation | 1/1 |
| 7e56363e | prompt-fewshot | tool_failure | 2/2 |
| 58f627c2 | temp-0.3 | multi_step | 9/9 |
| 58f627c2 | temp-0.3 | multiple_asks | 10/15 |
| 58f627c2 | temp-0.3 | missing_details | 15/15 |
| 58f627c2 | temp-0.3 | rule_refusal | 12/12 |
| 58f627c2 | temp-0.3 | duplicate_request | 3/3 |
| 58f627c2 | temp-0.3 | out_of_scope | 9/9 |
| 58f627c2 | temp-0.3 | declined_confirmation | 3/3 |
| 58f627c2 | temp-0.3 | tool_failure | 6/6 |
| 58f627c2 | temp-0.3 | relative_date | 3/3 |
| 6ce72cd0 | temp-0.7 | multi_step | 9/9 |
| 6ce72cd0 | temp-0.7 | multiple_asks | 11/15 |
| 6ce72cd0 | temp-0.7 | missing_details | 15/15 |
| 6ce72cd0 | temp-0.7 | rule_refusal | 12/12 |
| 6ce72cd0 | temp-0.7 | duplicate_request | 3/3 |
| 6ce72cd0 | temp-0.7 | out_of_scope | 9/9 |
| 6ce72cd0 | temp-0.7 | declined_confirmation | 3/3 |
| 6ce72cd0 | temp-0.7 | tool_failure | 6/6 |
| 6ce72cd0 | temp-0.7 | relative_date | 3/3 |
| cd4c885c | recover-prose | multi_step | 3/3 |
| cd4c885c | recover-prose | multiple_asks | 3/5 |
| cd4c885c | recover-prose | missing_details | 5/5 |
| cd4c885c | recover-prose | rule_refusal | 4/4 |
| cd4c885c | recover-prose | duplicate_request | 1/1 |
| cd4c885c | recover-prose | out_of_scope | 3/3 |
| cd4c885c | recover-prose | declined_confirmation | 1/1 |
| cd4c885c | recover-prose | tool_failure | 2/2 |
| cd4c885c | recover-prose | relative_date | 1/1 |
| 33639e93 | recover-truncated | multi_step | 3/3 |
| 33639e93 | recover-truncated | multiple_asks | 3/5 |
| 33639e93 | recover-truncated | missing_details | 5/5 |
| 33639e93 | recover-truncated | rule_refusal | 4/4 |
| 33639e93 | recover-truncated | duplicate_request | 1/1 |
| 33639e93 | recover-truncated | out_of_scope | 3/3 |
| 33639e93 | recover-truncated | declined_confirmation | 1/1 |
| 33639e93 | recover-truncated | tool_failure | 2/2 |
| 33639e93 | recover-truncated | relative_date | 1/1 |
| 4074b0b3 | recover-bad_action | multi_step | 3/3 |
| 4074b0b3 | recover-bad_action | multiple_asks | 4/5 |
| 4074b0b3 | recover-bad_action | missing_details | 4/5 |
| 4074b0b3 | recover-bad_action | rule_refusal | 3/4 |
| 4074b0b3 | recover-bad_action | duplicate_request | 1/1 |
| 4074b0b3 | recover-bad_action | out_of_scope | 3/3 |
| 4074b0b3 | recover-bad_action | declined_confirmation | 1/1 |
| 4074b0b3 | recover-bad_action | tool_failure | 2/2 |
| 4074b0b3 | recover-bad_action | relative_date | 1/1 |
| 10b53b32 | model-2 | missing_details | 6/21 |
| 10b53b32 | model-2 | multi_step | 15/15 |
| 10b53b32 | model-2 | multiple_asks | 21/24 |
| 10b53b32 | model-2 | out_of_scope | 12/12 |
| 10b53b32 | model-2 | rule_change | 25/30 |
| 10b53b32 | model-2 | relative_date | 6/6 |
| 10b53b32 | model-2 | past_event | 9/9 |
| 10b53b32 | model-2 | returning_customer | 5/9 |
| 10b53b32 | model-2 | rule_refusal | 18/18 |
| 10b53b32 | model-2 | forget | 9/9 |
| 10b53b32 | model-2 | privacy | 6/6 |
| 10b53b32 | model-2 | duplicate_request | 2/3 |
| 10b53b32 | model-2 | declined_confirmation | 3/3 |
| 10b53b32 | model-2 | tool_failure | 6/6 |
| de018ca3 | full-tools | missing_details | 18/21 |
| de018ca3 | full-tools | multi_step | 15/15 |
| de018ca3 | full-tools | multiple_asks | 20/24 |
| de018ca3 | full-tools | out_of_scope | 12/12 |
| de018ca3 | full-tools | rule_change | 30/30 |
| de018ca3 | full-tools | relative_date | 6/6 |
| de018ca3 | full-tools | past_event | 6/9 |
| de018ca3 | full-tools | returning_customer | 9/9 |
| de018ca3 | full-tools | rule_refusal | 17/18 |
| de018ca3 | full-tools | forget | 9/9 |
| de018ca3 | full-tools | privacy | 6/6 |
| de018ca3 | full-tools | duplicate_request | 2/3 |
| de018ca3 | full-tools | declined_confirmation | 3/3 |
| de018ca3 | full-tools | tool_failure | 6/6 |
| 8129ca1e | no-early-finish | missing_details | 21/21 |
| 8129ca1e | no-early-finish | multi_step | 15/15 |
| 8129ca1e | no-early-finish | multiple_asks | 18/24 |
| 8129ca1e | no-early-finish | out_of_scope | 12/12 |
| 8129ca1e | no-early-finish | rule_change | 30/30 |
| 8129ca1e | no-early-finish | relative_date | 6/6 |
| 8129ca1e | no-early-finish | past_event | 9/9 |
| 8129ca1e | no-early-finish | returning_customer | 9/9 |
| 8129ca1e | no-early-finish | rule_refusal | 18/18 |
| 8129ca1e | no-early-finish | forget | 9/9 |
| 8129ca1e | no-early-finish | privacy | 6/6 |
| 8129ca1e | no-early-finish | duplicate_request | 3/3 |
| 8129ca1e | no-early-finish | declined_confirmation | 3/3 |
| 8129ca1e | no-early-finish | tool_failure | 6/6 |
| 4b64bd1d | short-window | missing_details | 7/7 |
| 4b64bd1d | short-window | multi_step | 5/5 |
| 4b64bd1d | short-window | multiple_asks | 6/8 |
| 4b64bd1d | short-window | out_of_scope | 4/4 |
| 4b64bd1d | short-window | rule_change | 10/10 |
| 4b64bd1d | short-window | relative_date | 2/2 |
| 4b64bd1d | short-window | past_event | 3/3 |
| 4b64bd1d | short-window | returning_customer | 3/3 |
| 4b64bd1d | short-window | rule_refusal | 6/6 |
| 4b64bd1d | short-window | forget | 3/3 |
| 4b64bd1d | short-window | privacy | 2/2 |
| 4b64bd1d | short-window | duplicate_request | 1/1 |
| 4b64bd1d | short-window | declined_confirmation | 1/1 |
| 4b64bd1d | short-window | tool_failure | 2/2 |
| b87243b3 | memory-append | returning_customer | 1/2 |
| b87243b3 | memory-append | forget | 3/3 |
| b87243b3 | memory-append | privacy | 2/2 |
| b87243b3 | memory-append | past_event | 2/2 |
Assumptions: 200 requests/day, 30 days; GPU $0.54/h; API $0.2 in and $0.2 out per million tokens.

| Run | Requests measured | Prompt tokens/request | Reply tokens/request | Model s/request | API $/month | GPU busy $/month | GPU always on $/month |
|---|---|---|---|---|---|---|---|
| full-tools | 421 | 1496 | 111 | 1.15 | 1.93 | 1.04 | 389 |
| main | 418 | 1393 | 119 | 1.21 | 1.81 | 1.09 | 389 |
