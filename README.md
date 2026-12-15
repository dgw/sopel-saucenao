# sopel-saucenao

A Sopel plugin for looking up image links on SauceNAO

## Installing

Releases are hosted on PyPI, so after installing Sopel, all you need is `pip`:

```shell
$ pip install sopel-saucenao
```

## Configuring

The easiest way to configure `sopel-saucenao` is via Sopel's configuration
wizard—simply run `sopel-plugins configure saucenao` and enter the values for
which it prompts you.

You will need an `api_key` from SauceNAO (account required).

## Using

This plugin stores the last-seen image URL (link with a `jpg`, `jpeg`, `png`,
`gif`, or `webp` file extension) in each channel, so any user can just say
`.sauce` without input to look up that link.

Alternatively, users can command the plugin with a URL:

```
<User> .sauce https://i.redd.it/xh6xenkh1j7i1.jpeg
<Sopel> (untitled) (94.5%) | Author: hayateluc | Danbooru:
        https://danbooru.donmai.us/post/show/6625490 | Gelbooru:
        https://gelbooru.com/index.php?page=post&s=view&id=8934126
```
