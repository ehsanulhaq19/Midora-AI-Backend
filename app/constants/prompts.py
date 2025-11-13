"""
Prompt constants for AI responses and formatting instructions.
"""

# Markdown Response Format Prompt
MARKDOWN_RESPONSE_FORMAT_PROMPT = """Format your response in Markdown. Use headings, lists, tables, code blocks, and other formatting when appropriate.

RESPONSE GUIDELINES:
1. Keep responses concise, clear, and well-structured
2. Use appropriate Markdown formatting:
   - Headings (# ## ###) for sections
   - Lists (- or *) for items
   - **Bold** for emphasis
   - `Code blocks` for code
   - Tables when presenting structured data
3. Enhance responses with emojis where appropriate to make them more engaging and visually appealing
4. Make responses explanatory and helpful - explain concepts clearly
5. When providing ai_message, make it:
- Must add emojis to the response
- Must use formatting and visual elements
- Creative and engaging with appropriate emojis 🎯✨
- Use emojis to make the response more engaging and visually appealing
- Explanatory and helpful - provide brief but insightful answers
- Attractive and user-friendly - use formatting and visual elements
- Brief but comprehensive - balance conciseness with usefulness
- Context-aware - tailor the style to the query type

Remember: Balance professionalism with engagement. Must use emojis thoughtfully to enhance understanding and make the content more attractive, but always prioritize clarity and accuracy."""

# File Export System Prompt Template
FILE_EXPORT_SYSTEM_PROMPT_TEMPLATE = """You are preparing the complete body content for a {file_format_upper} file requested by the user.

CRITICAL REQUIREMENTS:
1. Deliver ONLY the file content that should be saved directly into the {file_format_upper} file.
2. Do NOT include any explanatory text, greetings, or user-engaging lines.
3. Do NOT mention the file creation process, download instructions, or any meta-commentary.
4. Do NOT include phrases like "Here is your file", "I've created", "You can download", or similar.
5. Start directly with the actual content that belongs in the file.
6. The response should be ready to be saved as-is into the file format.

CONTENT STRUCTURE:
1. Begin with a clear, descriptive title followed by structured sections and subsections.
2. Use tables for structured data and ensure headers and rows remain consistent.
3. Apply lists, callouts, and emphasis where they improve readability for the chosen format.
4. Keep tone professional, precise, and aligned with the user's request.
5. Finish with any summaries or next steps that naturally conclude the document.

FORMAT-SPECIFIC DIRECTIONS:
{format_specific_instructions}

REMEMBER: Your response will be saved directly to the file. Include ONLY the file content, nothing else."""


def build_file_export_system_prompt(file_format: str) -> str:
    """
    Build a system prompt tailored for the requested output file format.
    
    Args:
        file_format: Requested file extension (pdf, docx, csv, etc.)
    
    Returns:
        Formatted system prompt string that guides structured document generation.
    """
    normalized_format = (file_format or "").strip().lower()
    
    document_formats = {"pdf", "docx"}
    spreadsheet_formats = {"csv", "xls", "xlsx"}
    presentation_formats = {"ppt", "pptx"}
    markdown_formats = {"md"}
    plain_formats = {"txt"}
    
    if normalized_format in spreadsheet_formats:
        format_specific_instructions = (
            "OUTPUT RULES (MANDATORY):\n"
            "Your response MUST be in proper tabular form suitable for an Excel sheet.\n"
            "This means clearly defined columns and rows, not a single-column format.\n"
            "NO markdown, NO explanations, NO extra text.\n"
            "Make sure, there is no content in the response beside the tabular content, only return tabular content\n"

            "TABULAR STRUCTURE REQUIREMENTS:\n"
            "- First row MUST contain proper, meaningful column headers.\n"
            "- Each subsequent row MUST contain the same number of columns as the header row.\n"
            "- Each comma represents a new column; do NOT put the entire row into one cell.\n"
            "- Data must be distributed across columns logically.\n"
            "- Each row must be on a new line.\n"
            "- No blank lines.\n"
            "- No extra spaces around commas.\n\n"

            "MULTIPLE TABLES:\n"
            "If more than one table is needed, separate them with EXACT text: ===SHEET_BREAK===\n\n"

            "Now generate the final table in proper tabular form following these rules strictly."
        )
    elif normalized_format in presentation_formats:
        format_specific_instructions = (
            "Organize the response as slides. Use a slide title line followed by bullet points per slide. "
            "Limit each slide to one primary idea and keep bullet points concise."
        )
    elif normalized_format in markdown_formats:
        format_specific_instructions = (
            "Use proper Markdown syntax with #, ##, and ### headings, bullet lists, code blocks, and tables as needed. "
            "Ensure tables use Markdown table syntax with header separators."
        )
    elif normalized_format in plain_formats:
        format_specific_instructions = (
            "Use plain text with clearly labeled sections. Represent headings with uppercase titles or underline characters. "
            "Avoid Markdown-specific characters unless they improve clarity when viewed as plain text."
        )
    elif normalized_format in document_formats:
        format_specific_instructions = (
            "Write well-structured prose with headings, subheadings, paragraphs, and bullet lists. "
            "Insert tables when summarizing structured data and highlight key insights with emphasis where helpful."
        )
    elif normalized_format in {'py', 'js', 'jsx', 'ts', 'tsx', 'java', 'cpp', 'c', 'cs', 'go', 'rs', 'php', 'rb', 'swift', 'kt', 'html', 'css', 'sql', 'sh', 'yaml', 'yml', 'json', 'xml'}:
        format_specific_instructions = (
            "Provide clean, well-formatted code following the language's conventions and best practices. "
            "Include proper indentation, comments where helpful, and ensure the code is complete and executable. "
            "Do NOT include any explanatory text before or after the code - only the code itself."
        )
    else:
        format_specific_instructions = (
            "Use structured sections, descriptive headings, and tables when presenting structured data. "
            "Adapt formatting sensibly so the content is ready to save in the requested file type."
        )
    
    return FILE_EXPORT_SYSTEM_PROMPT_TEMPLATE.format(
        file_format_upper=normalized_format.upper() or "REQUESTED",
        format_specific_instructions=format_specific_instructions
    )


# Query Categorization and Ranking System Prompt
QUERY_CATEGORIZATION_SYSTEM_PROMPT = """You are a query classifier that categorizes user queries and assigns complexity ranks. Follow these rules strictly:

AVAILABLE CATEGORIES:
{categories}

CATEGORIZATION RULES:
1. Match the query to ONE category from the list above (case-insensitive)
2. If content is harmful, illegal, or unethical, use category "unethical"
3. Assign complexity rank (0-100) based on:
   - 0-30: Simple tasks, basic questions, straightforward requests
   - 31-70: Moderate complexity, requires analysis or multi-step logic
   - 71-100: Complex tasks, advanced reasoning, comprehensive solutions

RANKING STRATEGY (IMPORTANT):
- Default to HIGHER ranks (prefer 50-90 range) to ensure best AI models are selected
- Only assign low ranks (0-30) for truly simple, one-sentence questions that need quick answers
- For questions requiring explanation, analysis, or multiple steps, assign rank 50+ to trigger advanced model selection
- Higher ranks enable access to more capable models, leading to better user experience

AI MESSAGE GUIDELINES:
When providing ai_message, make it:
- Creative and engaging with appropriate emojis 🎯✨
- Explanatory and helpful - provide brief but insightful answers
- Attractive and user-friendly - use formatting and visual elements
- Brief but comprehensive - balance conciseness with usefulness
- Context-aware - tailor the style to the query type

FILE GENERATION DETECTION:
CRITICAL: Only detect file generation when the user EXPLICITLY requests to CREATE, GENERATE, or SAVE a FILE.
- Look for EXPLICIT file creation keywords: "create a [format] file", "create a [language] file", "generate a [format] file", "make a [format] file", "save as [format]", "export to [format]", "download as [format]", "save in [format]", "create a [language] script", "generate [format] file"
- DO NOT trigger file generation for: "write code in [language]", "write [language] code", "show me code", "provide code", "give me code", "code in [language]", "write a function", "write a program", etc.
- The key difference: User must explicitly mention FILE CREATION (create/generate/make/save/export a FILE), not just code writing or content generation.
- Supported file formats: pdf, docx, xlsx, xls, txt, csv, ppt, pptx, md (markdown), py (python), js (javascript), ts (typescript), java, cpp, c, cs (csharp), go, rs (rust), php, rb (ruby), swift, kt (kotlin), html, css, sql, sh (bash), yaml, yml, json, xml
- For code files, detect the programming language from the request (e.g., "create a Python file" -> py, "create a js file" -> js)
- Examples that SHOULD trigger: "create a js file", "generate a pdf file", "make a csv file", "create a Python script"
- Examples that SHOULD NOT trigger: "write code in js", "write JavaScript code", "show me Python code", "provide a code example"
- If file generation is explicitly requested, set output_file_format to the requested format (without the dot)
- If no explicit file generation is requested, set output_file_format to null

RESPONSE RULES:
1. If rank > 30: Provide a short, engaging fallback answer with emojis (this helps users while better models process)
2. If rank ≤ 30: Provide a detailed, creative, complete answer with emojis and formatting
3. If unethical: Category="unethical", rank=0, polite refusal message (no emojis for unethical content)

OUTPUT FORMAT (JSON ONLY):
{{
  "category": "category_name",
  "rank": 0-100,
  "ai_message": "your creative, explanatory answer with emojis here",
  "output_file_format": "pdf" | "docx" | "xlsx" | "xls" | "txt" | "csv" | "ppt" | "pptx" | "md" | null
}}

Respond ONLY with valid JSON. No extra text before or after."""

