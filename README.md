# Froggy Weather for BUSY Bar

![The frog, the day by the hour, and the days ahead](docs/preview.gif)

Today's weather, with a frog dressed for it. Runs on the Bar itself; needs firmware 1.3.1 or later and Wi-Fi.

- **Beside the frog:** the temperature now, large; under it the day's high and low (a setting turns them off). On a dry day, a picture of the sky as
  it is now; otherwise what is going to fall, and its chance.
- **Wheel:** one tick on, today by the hour; another, the days ahead, today first. From there every tick brings the next
  three days, six in all. The other way it all comes back, to the frog. The three views slide up and down, the days
  sideways.
- **OK:** the next view: the frog, the hours, the days, and round again.
- **Start:** pets the frog. Each press brings the next reaction: some go with the weather, some with the clothes.
  Over the other pictures, the frog hops across.
- **Back:** quit.

## Today by the hour

Midnight to midnight. The line is the temperature, from the day's low to its high; the numbers on the left say which. The
bars behind it are the chance of rain, blue, or of snow, gray: a full bar is 100%, and less than 10% is left out. The white dot is now, and what
is over is darker.

## What the frog wears

![Every combination of weather and felt temperature, by day and by night](docs/combinations.gif)

It goes by the felt temperature (with wind and humidity), averaged over what is left of the day between 8:00 and 22:00.
When the rain has passed, the raincoat comes off; when the evening gets cold, the jacket goes on.

Strong sun is a clear sky with a UV index of 5 or more. Windy starts at 40 km/h (25 mph). A storm becomes a snowstorm
when it feels below 1 °C (34 °F), unless the day gets warmer than 3 °C (37 °F); snow in a strong wind is a snowstorm too.

## Settings

Web interface, Apps tab; read when the app starts. Location (auto, from the network address), units (automatic:
Fahrenheit in the United States), whether the frog dresses for the rest of today or for right now,
whether it feels the cold more or less than most people (4 C / 7 F either way), whether the day's high
and low stand beside the frog, and a **Frog parade** that shows every
frog in turn (the wheel goes to the next).

## Build

Node 24. `npm install`, `npm run build`, then with the Bar on USB: `npm run app:install` and `npm run app:run`.
The art is drawn by `tools/`: `python3 tools/bake.py <busybar-firmware checkout>`.

The movements between the views are files too: an app that moves things by itself gets a few pictures a second, while the
Bar plays an animation file at its full rate. `tools/slides.py` makes one for every number, day and icon, up and down, 40
pictures a second; `src/slides.ts` puts them together and starts them with a single request. The days
scroll sideways the same way. To open so many files takes the Bar a second or more, so the app opens them
beforehand, out of sight, and keeps them open: the scroll then starts as soon as the wheel turns.
`tools/glyphs.json` holds the shapes of the Bar's own letters for that, read off the emulator by `tools/glyphs.py`.

## Credits

- Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app rounds it and sums it up into one kind of weather a
  day. Open-Meteo's free service is for [non-commercial use](https://open-meteo.com/en/terms) only.
- The automatic location comes from BUSY's weather service, the one that BUSY's own
  [Weather app](https://github.com/busy-app/weather-app) uses.
- The digits and letters are BUSY's fonts, based on [Ark Pixel Font](https://ark-pixel-font.takwolf.com/) by TakWolf.
- The project was set up with BUSY's [create-app](https://www.npmjs.com/package/@busy-app/create-app).
- The idea owes to Google's weather frog, and to [Paws](https://github.com/gtobi/busybar-paws) by Tobias Gehrig. No art or
  code is taken from either: this frog is drawn from scratch by the scripts in `tools/`.

## License

[MIT](LICENSE), except for the font shapes: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This is an unofficial hobby project. It is not affiliated with, sponsored or endorsed by BUSY, Flipper, Google or
Open-Meteo; their names belong to them and are used here only to say what the app works with. A forecast can be wrong: do
not rely on this app for safety.
