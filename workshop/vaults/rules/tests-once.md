# tests-once (ticket 22 rule)
While working, run only the narrowest check that proves the change you just made (one function, one flag). Run the repo's full test suite once, at the end. When it fails, read the failure and fix it; do not run the suite again to see the same failure.
