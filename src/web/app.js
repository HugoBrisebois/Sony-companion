const trackLabel = document.querySelector("#track");
const playButton = document.querySelector("#play-toggle");
const volumeSlider = document.querySelector("#volume");
const volumeLabel = document.querySelector("#volume-label");
const searchInput = document.querySelector("#search");
const libraryElement = document.querySelector("#library");
const message = document.querySelector("#message");

let tracks = [];

async function api(path, options = {}) {
    const headers = new Headers(options.headers);

    if (options.body) {
        headers.set("Content-Type", "application/json");
    }

    const response = await fetch(path, { ...options, headers });
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.detail || `Request failed (${response.status})`);
    }

    return result;
}

async function refreshStatus() {
    const status = await api("/api/audio/status");

    trackLabel.textContent = status.track || "No track selected";
    playButton.textContent = status.is_playing ? "Pause" : "Play";

    if (document.activeElement !== volumeSlider) {
        volumeSlider.value = status.volume;
        volumeLabel.textContent = `${status.volume}%`;
    }
}

function renderLibrary(query = "") {
    const search = query.trim().toLocaleLowerCase();
    libraryElement.replaceChildren();

    for (const track of tracks){
        if (!track.name.toLocaleLowerCase().includes(search)) continue;

        const button = document.createElement("button");
        button.type = "button";
        button.textContent = track.name;

        button.addEventListener("click", () => run(async () => {
            await api("/api/audio/play",{
                method: "POST",
                body: JSON.stringify({ index: track.index}),
            });
        }));
        libraryElement.append(button);
    }
}

async function run(action) {
    try {
        await action();
        message.textContent = "";
    } catch (error) {
        message.textContent = error.message;
    }
}

document.querySelector("#previous").addEventListener("click", () => run(async () => {
    await api("/api/audio/previous", {method: "POST"});
    await refreshStatus();
}));

playButton.addEventListener("click", () => run(async () => {
    await api("/api/audio/play", {method: "POST"});
    await refreshStatus();
}));

document.querySelector("#next").addEventListener("click", () => run(async () => {
    await api("/api/audio/next", {method: "POST"});
    await refreshStatus();
}));

volumeSlider.addEventListener("input", () => {
    volumeLabel.textContent = `${volumeSlider.value}%`;
});

volumeSlider.addEventListener("change", () => run(async () => {
    await api("/api/audio/volume", {
        method: "POST",
        body: JSON.stringify({level: Number(volumeSlider.value) }),
    });
    await refreshStatus();
}));

searchInput.addEventListener("input", () => {
    renderLibrary(searchInput.value);
});

async function start() {
    try{
        const library = await api("/api/audio/library/items");
        tracks = library.tracks;
        renderLibrary();
        await refreshStatus();

        setInterval(() => {
            run(refreshStatus);
        }, 1500);
    } catch (error) {
        message.textContent = error.message;
    }
}

start()