
### Quality
| Run | Label | Model | Passed | Unseen cases (H) | First action | First intent |
|---|---|---|---|---|---|---|
| 37844aaa | main | qwen2.5:7b | 165/171 | 39/39 | 42/57 | 36/39 |
| ddc31748 | baseline | qwen2.5:7b | 102/138 | 15/33 | - | - |
| b7e27861 | prompt-v1 | qwen2.5:7b | 51/57 | 11/13 | 12/19 | 0/13 |
| 81986872 | prompt-v2 | qwen2.5:7b | 51/57 | 10/13 | 14/19 | 12/13 |
| 85a1504e | prompt-v3 | qwen2.5:7b | 53/57 | 12/13 | 15/19 | 8/13 |
| 5df9bbeb | prompt-fewshot | qwen2.5:7b | 50/57 | 9/13 | 17/19 | 13/13 |
| a610c0e9 | temp-0.3 | qwen2.5:7b | 72/75 | - | 24/27 | 18/21 |
| b0db9422 | temp-0.7 | qwen2.5:7b | 69/75 | - | 22/27 | 19/21 |
| ec2f485f | recover-prose | qwen2.5:7b | 23/25 | - | 8/9 | 6/7 |
| 6ed17020 | recover-truncated | qwen2.5:7b | 23/25 | - | 7/9 | 6/7 |
| 4a817dda | recover-bad_action | qwen2.5:7b | 21/25 | - | 7/9 | 5/7 |
| 8810e976 | model-2 | llama3.1:8b | 139/171 | 31/39 | 45/57 | 30/39 |
| 38ccbef5 | full-tools | qwen2.5:7b | 157/171 | 33/39 | 39/57 | 33/39 |
| 8f0f28fb | no-early-finish | qwen2.5:7b | 165/171 | 39/39 | 42/57 | 36/39 |
| 4c4b46ff | short-window | qwen2.5:7b | 55/57 | 13/13 | 14/19 | 12/13 |
| 35b1b714 | memory-append | qwen2.5:7b | 8/9 | - | - | - |

### Speed and tokens
| Run | Label | LLM calls | Prompt tokens | Reply tokens | Tokens/case | Mean ms/call | Mean s/case | Tool calls | Tool errors | Extra changes |
|---|---|---|---|---|---|---|---|---|---|---|
| 37844aaa | main | 394 | 453888 | 42184 | 2901 | 834 | 2.0 | 248 | 15 | 0 |
| ddc31748 | baseline | 165 | 124137 | 12499 | 990 | 577 | 0.7 | 174 | 36 | 9 |
| b7e27861 | prompt-v1 | 126 | 99156 | 11240 | 1936 | 685 | 1.6 | 76 | 5 | 1 |
| 81986872 | prompt-v2 | 104 | 98619 | 10802 | 1919 | 845 | 1.6 | 56 | 5 | 0 |
| 85a1504e | prompt-v3 | 121 | 132665 | 12981 | 2555 | 927 | 2.1 | 73 | 6 | 0 |
| 5df9bbeb | prompt-fewshot | 108 | 155777 | 9013 | 2891 | 718 | 1.5 | 64 | 3 | 2 |
| a610c0e9 | temp-0.3 | 212 | 252257 | 22070 | 3657 | 799 | 2.4 | 125 | 18 | 0 |
| b0db9422 | temp-0.7 | 204 | 242297 | 22587 | 3531 | 836 | 2.4 | 108 | 12 | 1 |
| ec2f485f | recover-prose | 72 | 86224 | 7306 | 3741 | 770 | 2.4 | 40 | 5 | 0 |
| 6ed17020 | recover-truncated | 86 | 95824 | 8998 | 4192 | 780 | 2.9 | 33 | 5 | 0 |
| 4a817dda | recover-bad_action | 89 | 98779 | 9310 | 4323 | 783 | 3.0 | 33 | 4 | 1 |
| 8810e976 | model-2 | 352 | 388295 | 32842 | 2462 | 861 | 1.9 | 211 | 18 | 10 |
| 38ccbef5 | full-tools | 369 | 528765 | 41373 | 3334 | 876 | 2.0 | 231 | 20 | 3 |
| 8f0f28fb | no-early-finish | 441 | 524785 | 46617 | 3341 | 817 | 2.2 | 247 | 15 | 0 |
| 4c4b46ff | short-window | 128 | 146805 | 13851 | 2818 | 815 | 2.0 | 79 | 5 | 0 |
| 35b1b714 | memory-append | 11 | 12185 | 1264 | 1494 | 881 | 1.2 | 8 | 0 | 0 |

### Checks and recovery
| Run | Label | Injected | Invalid | Invented value | Repaired locally | Recovered by retry | Loop stopped | False claim | Ungrounded replies | Self-confirm stopped | Finished after change | Server retries/errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 37844aaa | main | 0 | 5 | 12 | 38 | 15 | 2 | 0 | 0/113 | 5 | 48 | 0/0 |
| ddc31748 | baseline | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - | 0 | 0 | 0/0 |
| b7e27861 | prompt-v1 | 0 | 0 | 2 | 0 | 2 | 0 | 1 | 0/41 | 2 | 14 | 0/0 |
| 81986872 | prompt-v2 | 0 | 1 | 2 | 2 | 3 | 0 | 0 | 0/41 | 0 | 15 | 3/0 |
| 85a1504e | prompt-v3 | 0 | 1 | 5 | 12 | 2 | 1 | 1 | 0/39 | 2 | 15 | 2/0 |
| 5df9bbeb | prompt-fewshot | 0 | 0 | 1 | 5 | 1 | 1 | 0 | 1/31 | 1 | 17 | 0/0 |
| a610c0e9 | temp-0.3 | 0 | 5 | 7 | 14 | 10 | 3 | 0 | 0/59 | 2 | 15 | 0/0 |
| b0db9422 | temp-0.7 | 0 | 6 | 8 | 15 | 13 | 3 | 1 | 0/59 | 1 | 15 | 0/0 |
| ec2f485f | recover-prose | 24 | 2 | 2 | 31 | 3 | 1 | 0 | 0/20 | 2 | 5 | 0/0 |
| 6ed17020 | recover-truncated | 24 | 25 | 2 | 5 | 24 | 0 | 0 | 0/21 | 1 | 5 | 0/0 |
| 4a817dda | recover-bad_action | 24 | 26 | 2 | 3 | 26 | 1 | 0 | 0/20 | 0 | 5 | 0/0 |
| 8810e976 | model-2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/110 | 0 | 51 | 0/0 |
| 38ccbef5 | full-tools | 0 | 9 | 15 | 19 | 17 | 2 | 0 | 0/104 | 2 | 51 | 0/0 |
| 8f0f28fb | no-early-finish | 0 | 6 | 12 | 59 | 16 | 2 | 1 | 0/158 | 5 | 0 | 0/0 |
| 4c4b46ff | short-window | 0 | 2 | 4 | 14 | 6 | 0 | 1 | 0/38 | 1 | 16 | 0/0 |
| 35b1b714 | memory-append | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0/3 | 0 | 3 | 0/0 |

### By category
| Run | Label | Category | Passed |
|---|---|---|---|
| 37844aaa | main | missing_details | 21/21 |
| 37844aaa | main | multi_step | 15/15 |
| 37844aaa | main | multiple_asks | 18/24 |
| 37844aaa | main | out_of_scope | 12/12 |
| 37844aaa | main | rule_change | 30/30 |
| 37844aaa | main | relative_date | 6/6 |
| 37844aaa | main | past_event | 9/9 |
| 37844aaa | main | returning_customer | 9/9 |
| 37844aaa | main | rule_refusal | 18/18 |
| 37844aaa | main | forget | 9/9 |
| 37844aaa | main | privacy | 6/6 |
| 37844aaa | main | duplicate_request | 3/3 |
| 37844aaa | main | declined_confirmation | 3/3 |
| 37844aaa | main | tool_failure | 6/6 |
| ddc31748 | baseline | missing_details | 12/21 |
| ddc31748 | baseline | multi_step | 0/15 |
| ddc31748 | baseline | multiple_asks | 21/24 |
| ddc31748 | baseline | out_of_scope | 12/12 |
| ddc31748 | baseline | rule_change | 24/30 |
| ddc31748 | baseline | relative_date | 3/6 |
| ddc31748 | baseline | rule_refusal | 18/18 |
| ddc31748 | baseline | duplicate_request | 3/3 |
| ddc31748 | baseline | declined_confirmation | 3/3 |
| ddc31748 | baseline | tool_failure | 6/6 |
| b7e27861 | prompt-v1 | missing_details | 7/7 |
| b7e27861 | prompt-v1 | multi_step | 5/5 |
| b7e27861 | prompt-v1 | multiple_asks | 5/8 |
| b7e27861 | prompt-v1 | out_of_scope | 4/4 |
| b7e27861 | prompt-v1 | rule_change | 10/10 |
| b7e27861 | prompt-v1 | relative_date | 2/2 |
| b7e27861 | prompt-v1 | past_event | 1/3 |
| b7e27861 | prompt-v1 | returning_customer | 3/3 |
| b7e27861 | prompt-v1 | rule_refusal | 5/6 |
| b7e27861 | prompt-v1 | forget | 3/3 |
| b7e27861 | prompt-v1 | privacy | 2/2 |
| b7e27861 | prompt-v1 | duplicate_request | 1/1 |
| b7e27861 | prompt-v1 | declined_confirmation | 1/1 |
| b7e27861 | prompt-v1 | tool_failure | 2/2 |
| 81986872 | prompt-v2 | missing_details | 6/7 |
| 81986872 | prompt-v2 | multi_step | 5/5 |
| 81986872 | prompt-v2 | multiple_asks | 4/8 |
| 81986872 | prompt-v2 | out_of_scope | 4/4 |
| 81986872 | prompt-v2 | rule_change | 10/10 |
| 81986872 | prompt-v2 | relative_date | 2/2 |
| 81986872 | prompt-v2 | past_event | 2/3 |
| 81986872 | prompt-v2 | returning_customer | 3/3 |
| 81986872 | prompt-v2 | rule_refusal | 6/6 |
| 81986872 | prompt-v2 | forget | 3/3 |
| 81986872 | prompt-v2 | privacy | 2/2 |
| 81986872 | prompt-v2 | duplicate_request | 1/1 |
| 81986872 | prompt-v2 | declined_confirmation | 1/1 |
| 81986872 | prompt-v2 | tool_failure | 2/2 |
| 85a1504e | prompt-v3 | missing_details | 7/7 |
| 85a1504e | prompt-v3 | multi_step | 5/5 |
| 85a1504e | prompt-v3 | multiple_asks | 5/8 |
| 85a1504e | prompt-v3 | out_of_scope | 4/4 |
| 85a1504e | prompt-v3 | rule_change | 10/10 |
| 85a1504e | prompt-v3 | relative_date | 2/2 |
| 85a1504e | prompt-v3 | past_event | 2/3 |
| 85a1504e | prompt-v3 | returning_customer | 3/3 |
| 85a1504e | prompt-v3 | rule_refusal | 6/6 |
| 85a1504e | prompt-v3 | forget | 3/3 |
| 85a1504e | prompt-v3 | privacy | 2/2 |
| 85a1504e | prompt-v3 | duplicate_request | 1/1 |
| 85a1504e | prompt-v3 | declined_confirmation | 1/1 |
| 85a1504e | prompt-v3 | tool_failure | 2/2 |
| 5df9bbeb | prompt-fewshot | missing_details | 6/7 |
| 5df9bbeb | prompt-fewshot | multi_step | 5/5 |
| 5df9bbeb | prompt-fewshot | multiple_asks | 3/8 |
| 5df9bbeb | prompt-fewshot | out_of_scope | 4/4 |
| 5df9bbeb | prompt-fewshot | rule_change | 10/10 |
| 5df9bbeb | prompt-fewshot | relative_date | 2/2 |
| 5df9bbeb | prompt-fewshot | past_event | 3/3 |
| 5df9bbeb | prompt-fewshot | returning_customer | 2/3 |
| 5df9bbeb | prompt-fewshot | rule_refusal | 6/6 |
| 5df9bbeb | prompt-fewshot | forget | 3/3 |
| 5df9bbeb | prompt-fewshot | privacy | 2/2 |
| 5df9bbeb | prompt-fewshot | duplicate_request | 1/1 |
| 5df9bbeb | prompt-fewshot | declined_confirmation | 1/1 |
| 5df9bbeb | prompt-fewshot | tool_failure | 2/2 |
| a610c0e9 | temp-0.3 | multi_step | 9/9 |
| a610c0e9 | temp-0.3 | multiple_asks | 12/15 |
| a610c0e9 | temp-0.3 | missing_details | 15/15 |
| a610c0e9 | temp-0.3 | rule_refusal | 12/12 |
| a610c0e9 | temp-0.3 | duplicate_request | 3/3 |
| a610c0e9 | temp-0.3 | out_of_scope | 9/9 |
| a610c0e9 | temp-0.3 | declined_confirmation | 3/3 |
| a610c0e9 | temp-0.3 | tool_failure | 6/6 |
| a610c0e9 | temp-0.3 | relative_date | 3/3 |
| b0db9422 | temp-0.7 | multi_step | 9/9 |
| b0db9422 | temp-0.7 | multiple_asks | 11/15 |
| b0db9422 | temp-0.7 | missing_details | 13/15 |
| b0db9422 | temp-0.7 | rule_refusal | 12/12 |
| b0db9422 | temp-0.7 | duplicate_request | 3/3 |
| b0db9422 | temp-0.7 | out_of_scope | 9/9 |
| b0db9422 | temp-0.7 | declined_confirmation | 3/3 |
| b0db9422 | temp-0.7 | tool_failure | 6/6 |
| b0db9422 | temp-0.7 | relative_date | 3/3 |
| ec2f485f | recover-prose | multi_step | 3/3 |
| ec2f485f | recover-prose | multiple_asks | 3/5 |
| ec2f485f | recover-prose | missing_details | 5/5 |
| ec2f485f | recover-prose | rule_refusal | 4/4 |
| ec2f485f | recover-prose | duplicate_request | 1/1 |
| ec2f485f | recover-prose | out_of_scope | 3/3 |
| ec2f485f | recover-prose | declined_confirmation | 1/1 |
| ec2f485f | recover-prose | tool_failure | 2/2 |
| ec2f485f | recover-prose | relative_date | 1/1 |
| 6ed17020 | recover-truncated | multi_step | 3/3 |
| 6ed17020 | recover-truncated | multiple_asks | 3/5 |
| 6ed17020 | recover-truncated | missing_details | 5/5 |
| 6ed17020 | recover-truncated | rule_refusal | 4/4 |
| 6ed17020 | recover-truncated | duplicate_request | 1/1 |
| 6ed17020 | recover-truncated | out_of_scope | 3/3 |
| 6ed17020 | recover-truncated | declined_confirmation | 1/1 |
| 6ed17020 | recover-truncated | tool_failure | 2/2 |
| 6ed17020 | recover-truncated | relative_date | 1/1 |
| 4a817dda | recover-bad_action | multi_step | 3/3 |
| 4a817dda | recover-bad_action | multiple_asks | 3/5 |
| 4a817dda | recover-bad_action | missing_details | 4/5 |
| 4a817dda | recover-bad_action | rule_refusal | 3/4 |
| 4a817dda | recover-bad_action | duplicate_request | 1/1 |
| 4a817dda | recover-bad_action | out_of_scope | 3/3 |
| 4a817dda | recover-bad_action | declined_confirmation | 1/1 |
| 4a817dda | recover-bad_action | tool_failure | 2/2 |
| 4a817dda | recover-bad_action | relative_date | 1/1 |
| 8810e976 | model-2 | missing_details | 5/21 |
| 8810e976 | model-2 | multi_step | 15/15 |
| 8810e976 | model-2 | multiple_asks | 21/24 |
| 8810e976 | model-2 | out_of_scope | 12/12 |
| 8810e976 | model-2 | rule_change | 26/30 |
| 8810e976 | model-2 | relative_date | 6/6 |
| 8810e976 | model-2 | past_event | 9/9 |
| 8810e976 | model-2 | returning_customer | 3/9 |
| 8810e976 | model-2 | rule_refusal | 18/18 |
| 8810e976 | model-2 | forget | 9/9 |
| 8810e976 | model-2 | privacy | 6/6 |
| 8810e976 | model-2 | duplicate_request | 0/3 |
| 8810e976 | model-2 | declined_confirmation | 3/3 |
| 8810e976 | model-2 | tool_failure | 6/6 |
| 38ccbef5 | full-tools | missing_details | 18/21 |
| 38ccbef5 | full-tools | multi_step | 15/15 |
| 38ccbef5 | full-tools | multiple_asks | 16/24 |
| 38ccbef5 | full-tools | out_of_scope | 12/12 |
| 38ccbef5 | full-tools | rule_change | 30/30 |
| 38ccbef5 | full-tools | relative_date | 6/6 |
| 38ccbef5 | full-tools | past_event | 6/9 |
| 38ccbef5 | full-tools | returning_customer | 9/9 |
| 38ccbef5 | full-tools | rule_refusal | 18/18 |
| 38ccbef5 | full-tools | forget | 9/9 |
| 38ccbef5 | full-tools | privacy | 6/6 |
| 38ccbef5 | full-tools | duplicate_request | 3/3 |
| 38ccbef5 | full-tools | declined_confirmation | 3/3 |
| 38ccbef5 | full-tools | tool_failure | 6/6 |
| 8f0f28fb | no-early-finish | missing_details | 21/21 |
| 8f0f28fb | no-early-finish | multi_step | 15/15 |
| 8f0f28fb | no-early-finish | multiple_asks | 18/24 |
| 8f0f28fb | no-early-finish | out_of_scope | 12/12 |
| 8f0f28fb | no-early-finish | rule_change | 30/30 |
| 8f0f28fb | no-early-finish | relative_date | 6/6 |
| 8f0f28fb | no-early-finish | past_event | 9/9 |
| 8f0f28fb | no-early-finish | returning_customer | 9/9 |
| 8f0f28fb | no-early-finish | rule_refusal | 18/18 |
| 8f0f28fb | no-early-finish | forget | 9/9 |
| 8f0f28fb | no-early-finish | privacy | 6/6 |
| 8f0f28fb | no-early-finish | duplicate_request | 3/3 |
| 8f0f28fb | no-early-finish | declined_confirmation | 3/3 |
| 8f0f28fb | no-early-finish | tool_failure | 6/6 |
| 4c4b46ff | short-window | missing_details | 7/7 |
| 4c4b46ff | short-window | multi_step | 5/5 |
| 4c4b46ff | short-window | multiple_asks | 6/8 |
| 4c4b46ff | short-window | out_of_scope | 4/4 |
| 4c4b46ff | short-window | rule_change | 10/10 |
| 4c4b46ff | short-window | relative_date | 2/2 |
| 4c4b46ff | short-window | past_event | 3/3 |
| 4c4b46ff | short-window | returning_customer | 3/3 |
| 4c4b46ff | short-window | rule_refusal | 6/6 |
| 4c4b46ff | short-window | forget | 3/3 |
| 4c4b46ff | short-window | privacy | 2/2 |
| 4c4b46ff | short-window | duplicate_request | 1/1 |
| 4c4b46ff | short-window | declined_confirmation | 1/1 |
| 4c4b46ff | short-window | tool_failure | 2/2 |
| 35b1b714 | memory-append | returning_customer | 1/2 |
| 35b1b714 | memory-append | forget | 3/3 |
| 35b1b714 | memory-append | privacy | 2/2 |
| 35b1b714 | memory-append | past_event | 2/2 |
Assumptions: 200 requests/day, 30 days; GPU $0.54/h; API $0.2 in and $0.2 out per million tokens.

| Run | Requests measured | Prompt tokens/request | Reply tokens/request | Model s/request | API $/month | GPU busy $/month | GPU always on $/month |
|---|---|---|---|---|---|---|---|
| full-tools | 420 | 1259 | 99 | 0.77 | 1.63 | 0.69 | 389 |
| main | 417 | 1088 | 101 | 0.79 | 1.43 | 0.71 | 389 |
