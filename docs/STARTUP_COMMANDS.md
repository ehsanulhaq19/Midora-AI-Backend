# Startup Commands Documentation

## Overview

The startup commands system provides a structured approach to handle application initialization tasks. All startup-related code has been organized into separate command files within the `app/commands/startup/` directory.

## Directory Structure

```
app/commands/
├── __init__.py
└── startup/
    ├── __init__.py
    ├── create_bot_user.py
    ├── seed_subscription_data.py
    └── run_startup_commands.py
```

## Command Files

### 1. create_bot_user.py

**Purpose**: Creates a bot user during application startup if it doesn't exist.

**Function**: `create_bot_user_command()`

**Description**:
- Initializes a database session
- Creates a BotUserService instance
- Calls the bot user creation service method
- Logs success or failure messages
- Properly closes the database session

**Bot User Details**:
- Email: bot@midora.ai
- Username: midora_bot
- Name: Midora Bot
- Type: BOT (user_type = 2)
- Status: Active and verified

### 2. seed_subscription_data.py

**Purpose**: Seeds the database with predefined subscription plans and configurations.

**Function**: `seed_subscription_data_command()`

**Description**:
- Initializes a database session
- Creates a SubscriptionDataSeeder instance
- Executes subscription data seeding
- Logs detailed results including counts of created entities
- Properly closes the database session

**Seeded Data**:
- **Plans**: Lite, Core, Power, Power+, Custom
- **Allowances**: Associated with each plan
- **Custom Plan Pricing**: Pricing configuration for custom plans
- **Custom Plan Rules**: Abuse prevention rules

#### SubscriptionDataSeeder Class

**Methods**:
- `seed_subscription_data()`: Main seeding method
- `_create_predefined_plans()`: Creates subscription plans and allowances
- `_create_custom_plan_pricing()`: Creates custom plan pricing configuration
- `_create_custom_plan_rules()`: Creates abuse prevention rules

### 3. run_startup_commands.py

**Purpose**: Orchestrates the execution of all startup commands.

**Function**: `run_startup_commands()`

**Description**:
- Executes all startup commands in the correct order
- Provides centralized logging for startup process
- Ensures proper initialization sequence

## Integration

### Main Application Integration

The startup commands are integrated into the main application through `app/main.py`:

```python
from app.commands.startup.run_startup_commands import run_startup_commands

init_database()
run_startup_commands()
```

### Execution Order

1. Database initialization
2. Bot user creation
3. Subscription data seeding
4. Application startup completion

## Error Handling

Each command implements proper error handling:

- **Database Session Management**: Proper session creation and cleanup
- **Exception Handling**: Try-catch blocks with appropriate logging
- **Service Integration**: Uses existing service layer for business logic
- **Logging**: Comprehensive logging for monitoring and debugging

## Benefits

### 1. Separation of Concerns
- Each startup task is isolated in its own command file
- Clear responsibility boundaries
- Easy to maintain and modify individual commands

### 2. Modularity
- Commands can be executed independently
- Easy to add new startup commands
- Reusable command structure

### 3. Maintainability
- Clear file organization
- Consistent code structure
- Easy to test individual commands

### 4. Scalability
- New startup tasks can be easily added
- Commands can be conditionally executed
- Support for different environments

## Adding New Startup Commands

To add a new startup command:

1. Create a new file in `app/commands/startup/`
2. Implement the command function with proper error handling
3. Add the command to `run_startup_commands.py`
4. Update this documentation

### Example Template

```python
"""
New Startup Command
Handles [specific task] during application startup
"""

import logging
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)

def new_startup_command():
    """
    [Description of what this command does].
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        # Command implementation
        logger.info("Command executed successfully")
    except Exception as e:
        logger.error(f"Error during command execution: {e}")
    finally:
        db.close()
```

## Testing

Each command should have corresponding unit tests:

- Test successful execution
- Test error handling
- Test database session management
- Test logging output

## Monitoring

Startup commands provide comprehensive logging:

- Success messages with details
- Error messages with context
- Performance metrics (counts, timing)
- Database operation results

This logging can be used for:
- Application health monitoring
- Debugging startup issues
- Performance optimization
- Audit trails 