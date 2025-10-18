import traceback
try:
    from telegram.ext import Application
    import weakref
    print('Imported Application:', Application)
    try:
        # Try building an application (may require token) — use builder with a fake token
        app = Application.builder().token('fake-token').build()
        print('Built application instance:', app)
        print('Type:', type(app))
        # Test weakref
        wr = weakref.ref(app)
        print('Weakref created:', wr)
    except Exception as e:
        print('Error while building/weakref:', e)
        traceback.print_exc()
except Exception as e:
    print('Import error:', e)
    traceback.print_exc()
