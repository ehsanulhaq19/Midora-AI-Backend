## File Export System Prompt

- `build_file_export_system_prompt(format)` creates a structured system instruction tailored to the requested export type.
- AI streaming now detects `output_file_format` and forwards the prompt to `AIRoutingService.generate_content_stream`.
- Routing propagates the prompt to provider services so OpenAI, Claude, Gemini, DeepSeek, and Ollama apply the correct layout while streaming.
- Supported format groups: documents (`pdf`, `docx`), spreadsheets (`csv`, `xls`, `xlsx`), presentations (`ppt`, `pptx`), markdown (`md`), and plain text (`txt`).
- Unit coverage: `test_manual_mode_passes_file_system_prompt` and `test_auto_mode_passes_file_system_prompt` validate prompt forwarding.
- Related modules: `app/constants/prompts.py`, `app/services/ai_content_streaming_service.py`, `app/services/ai_routing_service.py`.

