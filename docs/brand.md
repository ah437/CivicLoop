[Docs](README.md) / **Brand**

# Brand

<p align="center"><img src="../web/assets/brand/logo.svg" alt="CivicLoop logo" width="340"></p>

## The idea

Government forms used to come in three carbon copies: white for you, yellow for the department, pink for the file. Same number on all three. CivicLoop works the same way, with one request and three views, so I used the carbon copies as the visual theme.

The logo is a loop in three segments, one per copy, closed by a tick.

## Colours

| | Name | Hex | Used for |
|---|---|---|---|
| <img src="images/colour-141c4a.svg" alt="" width="40" height="20"> | Navy | `#141c4a` | Headers, buttons, the ring |
| <img src="images/colour-3f56b0.svg" alt="" width="40" height="20"> | Blue | `#3f56b0` | Charts, icons, focus |
| <img src="images/colour-f0b429.svg" alt="" width="40" height="20"> | Amber | `#f0b429` | The main action, messages on the move |
| <img src="images/colour-fff1b3.svg" alt="" width="40" height="20"> | Canary | `#fff1b3` | The team copy, ServiceNow |
| <img src="images/colour-fbdde4.svg" alt="" width="40" height="20"> | Pink | `#fbdde4` | The system copy, the database |
| <img src="images/colour-b81f2d.svg" alt="" width="40" height="20"> | Red | `#b81f2d` | Reference numbers, failures |
| <img src="images/colour-176b3a.svg" alt="" width="40" height="20"> | Green | `#176b3a` | Delivered, healthy |

The font is [Overpass](https://overpassfont.org), which is based on highway signs. Reference numbers and code use Overpass Mono. Icons are from [Lucide](https://lucide.dev).

## Social preview

[`social-preview.png`](images/social-preview.png) is the card people see when the repo is shared. GitHub only lets you set it by hand: **Settings**, **General**, **Social preview**.

## Changing something

Every logo and diagram is drawn by [`design/build.py`](../design/build.py) from the colours in [`design/kit.py`](../design/kit.py):

```bash
pip install fonttools brotli
python design/build.py
```

The film at the top of the main README is a web page, [`design/banner.html`](../design/banner.html), that [`design/banner_gif.py`](../design/banner_gif.py) turns into a GIF. It uses the same wards, icons, stages and wording as the app, and loops every 12 seconds. You'll need [gifsicle](https://www.lcdf.org/gifsicle/) too:

```bash
pip install playwright pillow numpy
playwright install chromium
python design/banner_gif.py
```

The app's stylesheet repeats the same values at the top of [`style.css`](../web/assets/style.css).

## Why there's no City logo

The City of Toronto logo is an official mark, and its [corporate identity policy](https://www.toronto.ca/wp-content/uploads/2026/03/9775-Corporate-Identity-Program-introduction-identity-policy.pdf) says third parties need permission to use it. The [open data licence](https://www.toronto.ca/city-government/accountability-operations-customer-service/access-city-information/open-data/open-data-licence/) covers data and specifically leaves out logos and official symbols. Using either the logo or the 311 mark could also make this look like a City product, which it isn't.

So the Toronto visuals come from something the licence does allow: the ward map, drawn from the City's own open data.

---

Previous: [How this was built](how-this-was-built.md)
