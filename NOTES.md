# NOTES

1. Fixed case-insensitive city alias matching using casefold().
2. Fixed experience parsing to select the minimum number of years.
3. Fixed duplicate detection using normalized company, title, city and cleaned URLs.
4. Added search() with city, role and fresher filters.
5. Added GET /jobs using Python's built-in HTTP server.
6. Added case-insensitive job-title searching and newest-first sorting.
7. Used Python standard-library HTTPServer instead of adding a web framework.
8. Kept the original supplied tests unchanged.
9. Verified all 3 supplied tests pass using pytest.
10. API deployment is not completed; tested locally.