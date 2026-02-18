# Query Category Ranking System Implementation

## Overview
This document describes the implementation of the Query Category Ranking System, which maps AI models and service providers to query categories with ranking information for intelligent AI routing and selection.

## System Architecture

### Database Schema

#### Enhanced `ai_model_query_categories` Table
The table now includes ranking fields for both AI providers and models:

```sql
CREATE TABLE ai_model_query_categories (
    id INTEGER PRIMARY KEY,
    uuid VARCHAR(36) UNIQUE NOT NULL,
    ai_model_id INTEGER NOT NULL REFERENCES ai_models(id),
    query_category_id INTEGER NOT NULL REFERENCES query_categories(id),
    ai_service_provider_id INTEGER NOT NULL REFERENCES ai_service_providers(id),
    ai_provider_max_rank SMALLINT NOT NULL DEFAULT 0,
    ai_provider_min_rank SMALLINT NOT NULL DEFAULT 0,
    ai_model_max_rank SMALLINT NOT NULL DEFAULT 0,
    ai_model_min_rank SMALLINT NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(ai_model_id, query_category_id, ai_service_provider_id)
);
```

### Key Components

#### 1. Models (`app/models/ai_model_query_category.py`)
Enhanced model with ranking fields:
- `ai_service_provider_id`: Links to the AI service provider
- `ai_provider_max_rank`: Maximum rank for the provider in this category (0-100)
- `ai_provider_min_rank`: Minimum rank for the provider in this category (0-100)
- `ai_model_max_rank`: Maximum rank for the model in this category (0-100)
- `ai_model_min_rank`: Minimum rank for the model in this category (0-100)

#### 2. Schemas (`app/schemas/ai_model_query_category.py`)
Updated schemas to include all ranking fields:
- `AiModelQueryCategoryCreate`: For creating relationships with ranking data
- `AiModelQueryCategoryUpdate`: For updating existing relationships
- `AiModelQueryCategoryResponse`: Response schema with all relationship details

#### 3. Repository (`app/repositories/ai_model_query_category_repository.py`)
New methods added:
- `get_relationship_by_model_category_provider()`: Find relationship by all three IDs
- `get_relationships_by_ai_service_provider_id()`: Get all relationships for a provider
- `delete_relationships_by_ai_service_provider_id()`: Bulk delete by provider

#### 4. Service (`app/services/ai_model_query_category_service.py`)
Enhanced business logic:
- `create_ai_model_query_category()`: Creates relationships with ranking data
- `get_relationship_by_model_category_provider()`: Retrieves specific relationship
- `get_relationships_by_ai_service_provider_id()`: Gets provider relationships
- `update_ai_model_query_category()`: Updates ranking fields

## Seed Command Implementation

### Overview
The seed command (`app/commands/startup/seed_query_category_data.py`) processes `CATEGORY_AI_MAPPING` from `model_constants.py` to populate the database with query categories and their associated AI model relationships.

### Flow

#### Step 1: Clean Old Categories
Removes any categories from the old `QUERY_CATEGORIES` constant to ensure clean data:
```python
old_category_names = [name.lower() for name in QUERY_CATEGORIES.values()]
# Delete categories matching old names (case insensitive)
```

#### Step 2: Process CATEGORY_AI_MAPPING
Iterates through the mapping data structure:

```python
CATEGORY_AI_MAPPING = [
    {
        "category_name": "creative_writing",
        "description": "Creative content...",
        "ai_service_providers": [
            {
                "service_provider_name": "claude",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 100,
                        "rank_min": 94
                    },
                    ...
                ]
            },
            ...
        ]
    },
    ...
]
```

#### Step 3: Create/Find Categories
For each category in `CATEGORY_AI_MAPPING`:
- Searches for existing category by name (case insensitive)
- Creates new category if not found

#### Step 4: Process Service Providers
For each service provider in the category:
- Finds provider by name (case insensitive)
- Extracts provider ranking (rank_max, rank_min)

#### Step 5: Process Models
For each model in the provider:
- Finds model by `api_model_name` (case insensitive)
- Extracts model ranking (rank_max, rank_min)

#### Step 6: Create Relationships
Creates `ai_model_query_category` relationship with:
- AI model ID
- Query category ID
- AI service provider ID
- Provider ranking (max/min)
- Model ranking (max/min)

### Helper Methods

#### `_find_or_create_category()`
Finds or creates a query category by name using case-insensitive matching.

#### `_find_service_provider()`
Finds an AI service provider by name using case-insensitive matching.

#### `_find_ai_model_by_api_name()`
Finds an AI model by API model name using case-insensitive matching.

#### `_create_or_update_relationship()`
Creates a new relationship between model, category, and provider with ranking data.

## Ranking System

### Rank Distribution
Ranks are distributed across 0-100 scale with no overlaps:
- Higher rank = Higher priority/capability
- Each provider has a rank range within each category
- Each model has a rank range within its provider

### Example Ranking
For "creative_writing" category:
- Claude: ranks 76-100 (highest priority)
  - claude-sonnet-4: 94-100
  - claude-3-7-sonnet: 85-93
  - claude-3-5-sonnet: 76-84
- OpenAI: ranks 51-75
  - gpt-4o: 67-75
  - gpt-4-turbo: 58-66
  - gpt-4o-mini: 51-57

## Usage

### Startup Integration
The seed command is automatically executed on application startup:

```python
from app.commands.startup.seed_query_category_data import seed_query_category_data_command

# In startup sequence
seed_query_category_data_command()
```

### Query for Rankings
To retrieve models for a specific category with rankings:

```python
from app.services.ai_model_query_category_service import AiModelQueryCategoryService

service = AiModelQueryCategoryService(db)
relationships = service.get_relationships_by_query_category_id(category_id)

# Relationships include ranking data for intelligent routing
for rel in relationships["data"]:
    print(f"Model: {rel.ai_model_id}")
    print(f"Provider ranks: {rel.ai_provider_min_rank}-{rel.ai_provider_max_rank}")
    print(f"Model ranks: {rel.ai_model_min_rank}-{rel.ai_model_max_rank}")
```

## Migration

### Migration File
Location: `alembic/versions/2025_10_09_1400-abc123def456_add_ranking_fields_to_ai_model_query_.py`

### Running Migration
```bash
# Apply migration
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Migration Steps
1. Drops old unique constraint
2. Adds new ranking columns
3. Adds `ai_service_provider_id` column
4. Migrates existing data
5. Creates new unique constraint including provider ID

## Benefits

### 1. Intelligent AI Routing
- Select optimal AI model based on query category
- Support for fallback models within ranking ranges
- Prioritize providers by capability per category

### 2. Cost Optimization
- Route to cost-effective models within acceptable rank ranges
- Balance quality vs. cost based on user tier

### 3. Performance Optimization
- Cache ranking data for fast lookups
- Pre-computed relationships reduce runtime calculations

### 4. Flexibility
- Easy to adjust rankings via configuration
- Support for multiple providers per category
- Category-specific model prioritization

## Configuration

### Adding New Categories
1. Add category to `CATEGORY_AI_MAPPING` in `model_constants.py`
2. Define provider rankings
3. Define model rankings
4. Run seed command

### Updating Rankings
1. Update `CATEGORY_AI_MAPPING` values
2. Delete existing relationships (or run seed command which will skip existing)
3. Relationships are idempotent - re-running seed is safe

## Error Handling

### Seed Command Errors
The seed command logs all errors but continues processing:
- Missing categories are reported but don't stop execution
- Missing providers/models are skipped with warnings
- Failed relationship creation is logged

### Recovery
To recover from failed seeding:
```bash
# Clean database
alembic downgrade -1
alembic upgrade head

# Re-run seed command
python -c "from app.commands.startup.seed_query_category_data import seed_query_category_data_command; seed_query_category_data_command()"
```

## Testing

### Unit Tests
Location: `test/unit/test_query_category_ranking.py`

Tests cover:
- Model field validation
- Repository CRUD operations
- Service business logic
- Seed command execution

### Integration Tests
Location: `test/feature/test_query_category_ranking_api.py`

Tests cover:
- End-to-end ranking system
- API endpoints for relationships
- Ranking-based model selection

## Future Enhancements

### Potential Improvements
1. Dynamic rank adjustment based on:
   - Model performance metrics
   - User feedback
   - Cost analysis
   - Response time

2. Machine learning integration:
   - Learn optimal model selection
   - Predict best model for query type
   - Adaptive ranking system

3. A/B testing support:
   - Test different ranking configurations
   - Measure impact on user satisfaction
   - Optimize rankings automatically

## API Endpoints

While this implementation focuses on backend data structure and seeding, future API endpoints could include:

### GET /api/v1/query-categories/{uuid}/models
Returns models for a category with ranking information.

### GET /api/v1/query-categories/{uuid}/best-model
Returns the highest-ranked model for a category.

### POST /api/v1/admin/query-categories/relationships
Admin endpoint to manually create relationships (requires admin role).

## Conclusion

The Query Category Ranking System provides a robust foundation for intelligent AI model selection and routing. The ranking system enables fine-grained control over model selection while maintaining flexibility for future enhancements.

