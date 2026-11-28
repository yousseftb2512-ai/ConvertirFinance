import os, tempfile, atexit
# Isolate test execution before importing the application.
_test_dir=tempfile.TemporaryDirectory(prefix='bankextract-tests-')
os.environ['BANKEXTRACT_DATA']=_test_dir.name
os.environ['BANKEXTRACT_ADMIN_PASSWORD']='TestOnly123456!'
atexit.register(_test_dir.cleanup)
