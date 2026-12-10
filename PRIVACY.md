# Resume Helper — Privacy information

Last updated: 2026-12-11

Resume Helper is an instruction-and-script plugin. This repository does not operate a resume-processing server, collect telemetry through its bundled code, or provide a hosted resume database.

## Data and processing

The skill may inspect resumes, job descriptions, previous versions, and candidate context that the user makes available to their agent. These files may contain names, contact details, employment history, or other personal information. The bundled PDF diagnostic script reads supplied files and returns JSON; it does not make network requests or write to the original PDF. Its optional Poppler subprocess is local to the execution environment.

The agent host may send conversation content, file contents, or tool output to its model provider, retain them under its own policies, or execute scripts in a cloud environment. Installing this plugin does not change those policies, and local script execution does not imply that agent-assisted review is fully offline. Review the applicable host's privacy settings before providing sensitive data.

## User control

- Supply only files needed for the requested review; redact sensitive details when possible.
- Detailed text and hyperlink output are optional in the diagnostic script. Version diffs contain extracted text.
- The skill does not require a dedicated account, API key, MCP server, or persistent storage of candidate data.
- Do not upload resumes or private audit results to repository issues or commits. Use synthetic examples.
- Manage conversation history, uploaded files, and cached outputs through the agent host or local environment. The repository maintainer cannot delete data held by the host.
- The skill instructs agents not to use external resume-scoring services or write personal data to a repository without explicit consent.

Questions or reports about the plugin can be submitted through the [repository issue tracker](https://github.com/arthur422tp/resume_helper/issues), without including personal information.
