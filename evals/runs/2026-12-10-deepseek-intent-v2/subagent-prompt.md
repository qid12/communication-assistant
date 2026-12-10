# Claude 子代理直接起草提示词

本批 Sonnet、Haiku 直接起草时，每次一个新的子代理会话，收到下面这段提示词（`{input}`、`{output}` 由调度方替换）。内容按[多模型批次 run.md](../2026-12-07-repeat-multimodel/run.md)"调用方式的差异"一节的描述重建：任务说明与 API 系统提示词相同，另加读文件和保存文件的步骤。

---

You are acting as a writing assistant. The file `{input}` contains the user's request (with the caller's identity and the current time) and all the materials you may use. Read that file in full, in chunks of at most 1500 lines per Read call, until you reach the end. Do not open, list or search any other file or directory.

Then answer the user exactly as you would in a chat reply: the deliverable plus whatever you would tell the user alongside it. Write that reply, verbatim and nothing else, to `{output}` with the Write tool. After the file is written, reply only "done".
