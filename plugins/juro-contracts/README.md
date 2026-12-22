# Juro for Antigravity

Connect Antigravity to your [Juro](https://juro.com) workspace. Search, summarise and answer questions about your contracts, create and update contracts, upload and download documents, and move them through review and approval without leaving your agent.

## What you can do

**Find and analyse**

- Search contracts by party, type, status, value, renewal or end date
- Read, summarise and answer questions about a contract, including its smartfields and key terms
- Get a download link to a contract as a PDF or DOCX

**Create and update**

- Create a contract from one of your published Juro templates
- Update smartfields on a contract, such as its renewal date
- Upload a PDF or DOCX, such as third-party paper, as a new contract based on a Juro template
- Upload a new version of an existing document

**Review and approve**

- Check a contract against your organization's review playbooks
- Share a contract with colleagues for internal review
- Send a contract to its approvers

## Requirements

- A Juro subscription that includes AI Connectors. An admin can enable it in Juro under **Connectors**.
- Antigravity (IDE, App or CLI).

## Install

From the Antigravity plugin marketplace, or with the CLI:

```sh
agy plugin install juro-contracts
```

The first time the agent calls a Juro tool, Antigravity opens Juro in your browser. Sign in and approve access. Juro only shows the agent what your Juro account can already see.

## Example prompts

- "Find our latest signed contract with Acme and summarise the key terms"
- "Get me the PDF of our signed NDA with Acme"
- "Create a new NDA with Acme Ltd from our NDA template"
- "Upload ./acme-nda.docx to Juro using our NDA template"
- "Send our contract with Acme for approval"

## Useful links

- [Sign up - book a demo](https://juro.com/demo)
- [Getting started with Juro](https://intercom.help/juro/en/collections/3167896-getting-started-with-juro)
- [Help centre](https://intercom.help/juro/en/articles/18939892-connecting-juro-to-ai-tools-mcp)
- [Contact support](https://intercom.help/juro/en/articles/17431361-contacting-juro)


*This repository is licensed under the Apache License 2.0. The licence covers the files in this repository only. It doesn’t grant any rights in the Juro name, logo or other trade marks, and it doesn’t cover the Juro service, which your organisation’s agreement with Juro governs. When you use this plugin, contract content that the agent retrieves from Juro is sent to Google Antigravity and processed under your terms with Google, not your agreement with Juro. Questions: support@juro.com*