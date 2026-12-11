# Notes App

A small Flask and PostgreSQL notes app by Sakina Abbas (FA23-BDS-055).

Every push to `main` starts a Jenkins pipeline that:

1. deploys the app with Docker Compose,
2. runs the [Selenium tests](https://github.com/sakinakazmi/notes-devops-tests) in headless Chrome inside Docker,
3. emails the results to the author of the pushed commit.
