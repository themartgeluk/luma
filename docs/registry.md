# LPM registry protocol

The initial registry implementation is a small index-and-archive protocol. It supports static HTTPS registries, localhost HTTP development servers, and local `file://` registries. There is no live public registry service operated by this repository yet.

## Layout

```text
registry/
  index/
    greeting.json
  packages/
    greeting/
      1.0.0.tar.gz
```

A package index contains a name, description and version records:

```json
{
  "name": "greeting",
  "description": "Greeting helpers",
  "versions": [{
    "version": "1.0.0",
    "archive": "packages/greeting/1.0.0.tar.gz",
    "sha256": "<64 lowercase hexadecimal characters>",
    "dependencies": {}
  }]
}
```

Clients request `GET index/<name>.json`, then fetch the archive path recorded by the index. Search uses `GET index/search.json?query=<term>` and returns an array of package metadata objects. The local file registry searches its index directory directly.

Publishing to a remote service uses `POST api/v1/publish` with a JSON body containing `metadata` and base64-encoded `archive_base64`. The bearer token is supplied through `LUMA_REGISTRY_TOKEN`. A server must authenticate the request, validate and scan the archive, enforce immutable name/version pairs, calculate its own SHA-256, atomically update the index, and return 200 or 201. This repository implements the client protocol; it does not deploy or operate the server.

For a local registry, publishing writes the archive and index directly to the configured directory and refuses duplicate versions.
