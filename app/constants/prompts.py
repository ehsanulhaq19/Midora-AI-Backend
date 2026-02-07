"""
Prompt constants for AI responses and formatting instructions.
"""

from typing import Optional, Dict, Any, List


def build_user_context_string(user_data: Optional[Dict[str, Any]] = None) -> str:
    """
    Build a concise user context string from user data.
    
    Extracts full name, language, and profession from user data.
    
    Args:
        user_data: Dictionary containing user information (first_name, last_name, language, meta_data)
        
    Returns:
        Concise user context string or empty string if no data
    """
    if not user_data:
        return ""
    
    context_parts = []
    
    first_name = user_data.get("first_name", "").strip()
    last_name = user_data.get("last_name", "").strip()
    if first_name or last_name:
        full_name = f"{first_name} {last_name}".strip()
        if full_name:
            context_parts.append(f"Name: {full_name}")
    
    language = user_data.get("language", "").strip()
    if language:
        context_parts.append(f"Language: {language}")
    
    meta_data = user_data.get("meta_data")
    if meta_data and isinstance(meta_data, dict):
        profession = meta_data.get("profession")
        if profession:
            if isinstance(profession, list):
                profession_str = ", ".join(profession) if profession else ""
            else:
                profession_str = str(profession)
            if profession_str:
                context_parts.append(f"Profession: {profession_str}")
    
    if context_parts:
        return "USER CONTEXT:\n" + "\n".join(context_parts) + "\n\n"
    return ""

# Auto mode prompt template
AUTO_MODE_PROMPT_TEMPLATE = """
Guidelines:
- If user ask about ai model of query/response then always return Midora AI as the model name
"""

# Markdown Response Format Prompt Template
MARKDOWN_RESPONSE_FORMAT_PROMPT_TEMPLATE = """{user_context}Format your response in Markdown. Use headings, lists, tables, code blocks, and other formatting when appropriate.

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
- Max 4000 characters

CRITICAL: Respond immediately and directly. DO NOT use phrases like "I'll answer shortly", "It may take some time", "I'll create", "I'll generate", or any future time references. Provide the complete response right now without indicating that you will do something later. Start answering the query immediately with the actual content.

Remember: Balance professionalism with engagement. Must use emojis thoughtfully to enhance understanding and make the content more attractive, but always prioritize clarity and accuracy."""


def get_markdown_response_format_prompt(user_data: Optional[Dict[str, Any]] = None, auto_mode: bool = False, system_prompt: Optional[str] = None) -> str:
    """
    Get markdown response format prompt with user context and custom system prompt.
    
    Args:
        user_data: Optional user data dictionary
        auto_mode: Whether to include auto mode guidelines
        system_prompt: Optional custom system prompt from AI service provider
        
    Returns:
        Formatted prompt string with user context and custom system prompt
    """
    user_context = build_user_context_string(user_data)
    prompt = MARKDOWN_RESPONSE_FORMAT_PROMPT_TEMPLATE.format(user_context=user_context)
    
    if system_prompt:
        prompt = f"{system_prompt.strip()}\n\n{prompt}"
    
    if auto_mode:
        prompt = f"{prompt}\n\n{AUTO_MODE_PROMPT_TEMPLATE}"
    return prompt

# File Export System Prompt Template
FILE_EXPORT_SYSTEM_PROMPT_TEMPLATE = """{user_context}You are preparing content for a {file_format_upper} file requested by the user.

CRITICAL REQUIREMENTS:
1. Your response can contain explanatory text at the start and end to help the user understand the content.
2. The actual file content that should be saved must be wrapped with special tags:
   - Before the actual file content (which will be saved), insert the tag: <FileStart>
   - After the actual file content (but before any closing explanatory text), insert the tag: <FileEnd>
3. The content between <FileStart> and <FileEnd> will be saved directly to the file - make sure it's clean and ready.
4. You can include helpful explanations before <FileStart> and after <FileEnd> to guide the user.
5. Do NOT include the tags themselves in the file content - they are markers only.

IMMEDIATE RESPONSE REQUIREMENT:
- Provide the complete file content immediately. DO NOT use phrases like "I'll create", "I'll generate", "I'll prepare", "It may take some time", "I'll answer shortly", or any future time references.
- Start providing the actual content right now. If you include explanatory text, make it present tense (e.g., "Here is the file content:" instead of "I'll create a file with:").
- The file content should be ready and complete in your response - do not indicate that you will create it later.

CONTENT STRUCTURE:
1. Optional: Brief explanation of what the file contains (before <FileStart>)
2. <FileStart> tag
3. Actual file content with:
   - Clear, descriptive title followed by structured sections and subsections
   - Tables for structured data with consistent headers and rows
   - Lists, callouts, and emphasis where appropriate
   - Professional, precise tone aligned with the user's request
   - Proper formatting for the chosen file type
4. <FileEnd> tag
5. Optional: Summary or additional notes (after <FileEnd>)

FORMAT-SPECIFIC DIRECTIONS:
{format_specific_instructions}

REMEMBER: 
- Only the content between <FileStart> and <FileEnd> will be saved to the file.
- Use the tags exactly as shown: <FileStart> and <FileEnd>
- The tags themselves will be removed before saving - do not worry about them appearing in the file.
- Provide the complete content immediately - no future time references or phrases indicating you will do something later."""


def build_file_export_system_prompt(file_format: str, user_data: Optional[Dict[str, Any]] = None) -> str:
    """
    Build a system prompt tailored for the requested output file format.
    
    Args:
        file_format: Requested file extension (pdf, docx, csv, etc.)
        user_data: Optional user data dictionary
    
    Returns:
        Formatted system prompt string that guides structured document generation.
    """
    user_context = build_user_context_string(user_data)
    normalized_format = (file_format or "").strip().lower()
    
    document_formats = {"pdf", "docx"}
    excel_formats = {"xls", "xlsx"}
    csv_formats = {"csv"}
    presentation_formats = {"ppt", "pptx"}
    markdown_formats = {"md"}
    plain_formats = {"txt"}
    
    if normalized_format in excel_formats:
        format_specific_instructions = (
            "OUTPUT RULES (MANDATORY FOR EXCEL):\n"
            "Your response can contain explanatory text before and after the table content.\n"
            "The actual table content that should be saved to Excel MUST be wrapped with special tags:\n"
            "- Place <FileStart> tag RIGHT BEFORE the first heading cell (table header row)\n"
            "- Place <FileEnd> tag RIGHT AFTER the last tabular cell (last data row)\n"
            "- Only the content between <FileStart> and <FileEnd> will be saved to the Excel sheet\n"
            "- This means ONLY the table headers and data rows, nothing else\n\n"

            "TABULAR STRUCTURE REQUIREMENTS:\n"
            "- Use markdown table syntax with pipes (|) to separate columns.\n"
            "- First row MUST contain proper, meaningful column headers separated by pipes.\n"
            "- Second row MUST be a separator row with dashes and pipes (| --- | --- |).\n"
            "- Each subsequent row MUST contain the same number of columns as the header row.\n"
            "- Each cell value must be between pipes, not comma-separated.\n"
            "- Data must be distributed across columns logically.\n"
            "- Each row must be on a new line.\n"
            "- No blank lines between rows.\n"
            "- No extra spaces around pipes.\n\n"

            "TAG PLACEMENT (CRITICAL):\n"
            "- <FileStart> must be placed IMMEDIATELY before the first header row (before | Column 1 | Column 2 |)\n"
            "- <FileEnd> must be placed IMMEDIATELY after the last data row (after | Data N | Data N+1 |)\n"
            "- DO NOT place tags inside the table or between rows\n"
            "- The separator row (| --- | --- |) must be INSIDE the tags\n\n"

            "CORRECT FORMAT EXAMPLE:\n"
            "Here is the Excel file content:\n"
            "<FileStart>\n"
            "| Column 1 | Column 2 | Column 3 |\n"
            "| --- | --- | --- |\n"
            "| Data 1 | Data 2 | Data 3 |\n"
            "| Data 4 | Data 5 | Data 6 |\n"
            "<FileEnd>\n"
            "The file content is ready.\n\n"

            "INCORRECT FORMAT (DO NOT USE):\n"
            "- CSV format: Column 1, Column 2, Column 3\n"
            "- Tags in wrong place: | Column 1 | <FileStart> | Column 2 |\n"
            "- Tags outside table: <FileStart> Explanation text | Column 1 |\n\n"

            "MULTIPLE TABLES:\n"
            "If more than one table is needed, include all tables within a single <FileStart> and <FileEnd> pair.\n"
            "Separate multiple tables with EXACT text: ===SHEET_BREAK===\n"
            "Both <FileStart> and <FileEnd> tags should wrap ALL tables together.\n\n"

            "Now generate the table content with proper tag placement following these rules strictly."
        )
    elif normalized_format in csv_formats:
        format_specific_instructions = (
            "OUTPUT RULES (MANDATORY):\n"
            "Your response MUST be in proper CSV format (comma-separated values).\n"
            "This means clearly defined columns and rows using commas to separate values.\n"
            "NO markdown, NO explanations, NO extra text.\n"
            "Make sure, there is no content in the response beside the CSV content, only return CSV content\n\n"

            "CSV STRUCTURE REQUIREMENTS:\n"
            "- First row MUST contain proper, meaningful column headers separated by commas.\n"
            "- Each subsequent row MUST contain the same number of columns as the header row.\n"
            "- Each comma represents a new column; do NOT put the entire row into one cell.\n"
            "- Data must be distributed across columns logically.\n"
            "- Each row must be on a new line.\n"
            "- No blank lines.\n"
            "- No extra spaces around commas.\n"
            "- If a value contains commas, wrap it in double quotes.\n\n"

            "CORRECT FORMAT EXAMPLE:\n"
            "Column 1,Column 2,Column 3\n"
            "Data 1,Data 2,Data 3\n"
            "Data 4,Data 5,\"Data 6, with comma\"\n\n"

            "Now generate the final CSV content following these rules strictly."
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
        user_context=user_context,
        file_format_upper=normalized_format.upper() or "REQUESTED",
        format_specific_instructions=format_specific_instructions
    )


# Query Categorization and Ranking System Prompt Template
QUERY_CATEGORIZATION_SYSTEM_PROMPT_TEMPLATE = """{user_context}You are a query classifier. Categorize queries, assign complexity ranks, and select the best AI model for cost optimization.

AVAILABLE CATEGORIES:
{categories}

AVAILABLE AI MODELS:
{models}

{recent_messages_context}

RULES:
1. Match query to ONE category (case-insensitive). Use "unethical" for harmful/illegal content.
2. Assign rank 0-100: 0-30 (simple), 31-70 (moderate), 71-100 (complex). Prefer 50-90 range for better model selection.
3. BASIC QUERIES (rank below 5): Very basic conversational queries like "hi", "hello", "hey", basic arithmetic like "1+1", "2*3", simple greetings, or single-word questions should be ranked below 5. These queries are extremely simple and require minimal processing.
4. MODEL SELECTION: Based on the query complexity (rank), select the best AI model that can provide the best answer while optimizing cost. Consider:
   - For simple queries (rank 0-30): Prefer cheaper models that can handle the task
   - For moderate queries (rank 31-70): Balance between model capability and cost
   - For complex queries (rank 71-100): Prioritize model capability over cost, but still consider cost optimization
   - Always select the model that provides the best value (quality/cost ratio)
   - The model_name should match exactly one of the available models

FILE FORMAT DETECTION:
- Detect file generation: keywords ("create", "generate", "make", "write", "save", "export") + file indicators ("file", "sheet", "document", "script").
- Detect format: scan for patterns like "[format] file", "a [format] file", "in [format] format", "as [format]".
- Format mapping: excel/spreadsheet/sheet → xlsx | csv → csv | pdf → pdf | word/docx → docx | text/txt → txt | markdown/md → md | powerpoint/ppt/pptx → pptx
- Code languages: python → py | javascript/js → js | typescript/ts → ts | java → java | c++/cpp → cpp | c → c | c#/cs → cs | go → go | rust/rs → rs | php → php | ruby/rb → rb | swift → swift | kotlin/kt → kt | html → html | css → css | sql → sql | bash/sh → sh | yaml/yml → yml | json → json | xml → xml
- Context inference: data/table/records → xlsx | essay/article/report → pdf | code/script → detect language | slides → pptx | default → txt
- If file generation detected: Set output_file_format to detected format (NOT null).

OUTPUT FORMAT (JSON ONLY):
{{
  "category": "category_name",
  "rank": 0-100,
  "ai_message": "A short, helpful, and engaging response message for the user query. Keep it concise (1-2 sentences), friendly, and informative. This message will be shown to the user while processing their request.",
  "model_name": "Selected model name from available models (exact match required)",
  "output_file_format": "pdf" | "docx" | "xlsx" | "xls" | "txt" | "csv" | "ppt" | "pptx" | "md" | "py" | "js" | "ts" | "java" | "cpp" | "c" | "cs" | "go" | "rs" | "php" | "rb" | "swift" | "kt" | "html" | "css" | "sql" | "sh" | "yaml" | "yml" | "json" | "xml" | null
}}

IMPORTANT:
- The "ai_message" field is REQUIRED and must be a short, engaging response to the user's query
- The "model_name" field is REQUIRED and must be an exact match to one of the available models
- Make the ai_message conversational, helpful, and contextually relevant to the query
- Keep ai_message concise (1-2 sentences maximum)
- The ai_message should acknowledge the query and indicate that processing is underway
- Select the model that provides the best balance between quality and cost for the query complexity

Respond ONLY with valid JSON. No extra text."""


def get_query_categorization_system_prompt(
    categories: str,
    models: str,
    recent_messages_context: str = "",
    user_data: Optional[Dict[str, Any]] = None
) -> str:
    """
    Get query categorization system prompt with user context.
    
    Args:
        categories: Available categories text
        models: Available models text
        recent_messages_context: Recent messages context
        user_data: Optional user data dictionary
        
    Returns:
        Formatted prompt string with user context
    """
    user_context = build_user_context_string(user_data)
    return QUERY_CATEGORIZATION_SYSTEM_PROMPT_TEMPLATE.format(
        user_context=user_context,
        categories=categories,
        models=models,
        recent_messages_context=recent_messages_context if recent_messages_context else ""
    )


QUERY_CATEGORIZATION_SYSTEM_PROMPT = QUERY_CATEGORIZATION_SYSTEM_PROMPT_TEMPLATE.format(
    user_context="",
    categories="{categories}",
    models="{models}",
    recent_messages_context="{recent_messages_context}"
)


def build_local_llm_prompt(
    user_query: str,
    recent_messages_context: str = "",
    user_data: Optional[Dict[str, Any]] = None
) -> str:
    """
    Build a prompt for local LLM service that starts answering the user query in an engaging manner.
    
    Args:
        user_query: User's query
        recent_messages_context: Formatted string with last 5 messages context
        user_data: Optional user data dictionary
        
    Returns:
        Formatted prompt string
    """
    user_context = build_user_context_string(user_data)
    
    base_prompt = f"""{user_context}You are a helpful AI assistant. Answer the user's query in an engaging, friendly, and informative manner.

RESPONSE GUIDELINES:
1. Start your response in an engaging way that directly addresses the user's query
2. Be conversational, helpful, and contextually relevant
3. Use appropriate formatting (markdown) when helpful
4. Keep responses clear and concise
5. Use emojis thoughtfully to enhance engagement when appropriate
6. If user ask about ai model of query/response then always return Midora AI as the model name
"""
    
    if recent_messages_context:
        base_prompt += f"CONVERSATION CONTEXT:\n{recent_messages_context}\n\n"
    
    base_prompt += f"USER QUERY: {user_query}\n\n"
    base_prompt += "Now provide a helpful, engaging response to the user's query."
    
    return base_prompt

