# file: backend/test_import.py

print("--- [TEST SCRIPT] Attempting to import auth router directly... ---")

try:
    # We are trying to do the exact same import as main.py
    from app.api.auth import router

    print("--- [TEST SCRIPT] SUCCESS: Imported 'router' from 'app.api.auth' successfully! ---")
    print(f"--- [TEST SCRIPT] The imported object is of type: {type(router)} ---")

except Exception as e:
    # If there is ANY error during the import, this will catch it and print it.
    print(f"--- [TEST SCRIPT] FAILED: An exception occurred during import. ---")
    import traceback

    traceback.print_exc()