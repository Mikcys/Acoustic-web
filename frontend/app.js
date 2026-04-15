const statusEl = document.getElementById("status");
const delayBarEl = document.getElementById("delayBar");
const delayValueEl = document.getElementById("delayValue");
const toleranceEl = document.getElementById("tolerance");
const toleranceValueEl = document.getElementById("toleranceValue");
const startBtn = document.getElementById("startBtn");

let isStreaming = false;

function updateStatus(result) {
  statusEl.textContent = result.status;
  statusEl.classList.toggle("active", Boolean(result.active));
  statusEl.classList.toggle("muted", !Boolean(result.active));
  const clampedDelay = Math.min(20, Number(result.delay || 0));
  delayBarEl.value = clampedDelay;
  delayValueEl.textContent = String(result.delay || 0);
}

async function postTolerance(value) {
  await fetch("/api/tolerance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tolerance: Number(value) }),
  });
}

toleranceEl.addEventListener("input", async (event) => {
  const value = event.target.value;
  toleranceValueEl.textContent = value;
  try {
    await postTolerance(value);
  } catch (error) {
    console.error("Failed to update tolerance", error);
  }
});

async function sendAudioSamples(interleavedSamples) {
  const response = await fetch("/api/process", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      channels: 2,
      samples: interleavedSamples,
    }),
  });

  if (!response.ok) {
    throw new Error(`API failed: ${response.status}`);
  }
  return response.json();
}

function monoToPseudoStereo(floatArray) {
  const interleaved = new Array(floatArray.length * 2);
  for (let i = 0; i < floatArray.length; i += 1) {
    const sample = floatArray[i];
    // Browser mics are often mono; duplicate into L/R so backend keeps its shape.
    interleaved[i * 2] = sample;
    interleaved[i * 2 + 1] = sample;
  }
  return interleaved;
}

async function startMicrophone() {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      channelCount: 1,
      echoCancellation: false,
      noiseSuppression: false,
      autoGainControl: false,
    },
  });

  const audioContext = new AudioContext({ sampleRate: 48000 });
  const source = audioContext.createMediaStreamSource(stream);
  const processor = audioContext.createScriptProcessor(1024, 1, 1);

  processor.onaudioprocess = async (event) => {
    if (!isStreaming) {
      return;
    }
    const input = event.inputBuffer.getChannelData(0);
    const payload = monoToPseudoStereo(input);
    try {
      const result = await sendAudioSamples(payload);
      if (result && !result.error) {
        updateStatus(result);
      }
    } catch (error) {
      console.error("Processing error:", error);
    }
  };

  source.connect(processor);
  processor.connect(audioContext.destination);
}

startBtn.addEventListener("click", async () => {
  if (isStreaming) {
    return;
  }
  isStreaming = true;
  startBtn.disabled = true;
  startBtn.textContent = "Microphone Running";

  try {
    await startMicrophone();
  } catch (error) {
    console.error(error);
    startBtn.disabled = false;
    startBtn.textContent = "Start Microphone";
    isStreaming = false;
    alert("Could not start microphone. Please allow microphone access.");
  }
});
