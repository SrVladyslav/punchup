# pgadmin

`servers.json` registers the punchup database in pgAdmin. It is read on every start, so servers added by hand in pgAdmin are replaced. The password comes from a file that `docker-compose.yml` writes when the container starts.
