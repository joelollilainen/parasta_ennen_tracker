(() => {
  const { BarcodeDetector, prepareZXingModule } = window.BarcodeDetectionAPI;
  const wasmUrl = document.currentScript.dataset.wasmUrl;

  // The library downloads its WebAssembly file from a CDN unless told otherwise.
  prepareZXingModule({ overrides: { locateFile: () => wasmUrl } });

  const SCAN_INTERVAL_MS = 100;
  const detector = new BarcodeDetector({
    formats: ["ean_13", "ean_8", "upc_a", "upc_e"],
  });

  const video = document.getElementById("camera");
  const statusText = document.getElementById("status");
  const barcodeText = document.getElementById("barcode");
  const startButton = document.getElementById("start");
  const stopButton = document.getElementById("stop");

  let stream = null;

  function cameraErrorMessage(error) {
    if (error.name === "NotAllowedError") {
      return "Kameran käyttö on estetty. Salli kamera selaimen asetuksista.";
    }
    if (error.name === "NotFoundError") {
      return "Laitteesta ei löytynyt kameraa.";
    }
    return "Kameran avaaminen ei onnistunut. Yritä uudelleen.";
  }

  function stopCamera() {
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = true;
    stopButton.hidden = true;
    startButton.hidden = false;
    startButton.disabled = false;
  }

  async function scan(activeStream) {
    // A different stream means the camera was closed or restarted meanwhile.
    while (stream === activeStream) {
      const [result] = await detector.detect(video);
      if (stream !== activeStream) return;

      if (result) {
        stopCamera();
        barcodeText.textContent = result.rawValue;
        barcodeText.hidden = false;
        statusText.textContent = "Viivakoodi luettu:";
        startButton.textContent = "Skannaa uudelleen";
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, SCAN_INTERVAL_MS));
    }
  }

  async function startCamera() {
    barcodeText.hidden = true;

    // Browsers only expose the camera on HTTPS pages (and localhost).
    if (!navigator.mediaDevices?.getUserMedia) {
      statusText.textContent = "Kamera vaatii suojatun HTTPS-yhteyden.";
      return;
    }

    startButton.disabled = true;
    statusText.textContent = "Avataan kameraa…";
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: "environment",
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      video.srcObject = stream;
      video.hidden = false;
      await video.play();
    } catch (error) {
      stopCamera();
      statusText.textContent = cameraErrorMessage(error);
      return;
    }

    startButton.hidden = true;
    stopButton.hidden = false;
    statusText.textContent = "Pidä viivakoodi kuvan keskellä.";
    try {
      await scan(stream);
    } catch (error) {
      console.error(error);
      stopCamera();
      statusText.textContent = "Viivakoodin lukeminen ei onnistunut. Yritä uudelleen.";
    }
  }

  startButton.addEventListener("click", startCamera);
  stopButton.addEventListener("click", () => {
    stopCamera();
    statusText.textContent = "Kamera suljettu.";
  });
})();
