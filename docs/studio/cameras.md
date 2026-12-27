# IP Cameras, including Yoosee

Domus reads cameras via **RTSP**, directly over the home network. Images do not pass through the manufacturer's website.

## Live View

In **Home**, each camera has its own tab. Click it to see the live image, at about 8 frames per second, and Domus answers based on what it shows. **Capture frame** freezes the image; **Close image** releases the camera. 🟢 Tested with a Hikvision DS-2CD3125G0-IS: 1.2 seconds to the first image.

**All together:** In **Home**, under **Home cameras**, click **Watch all live**. Click an image to enlarge it. **Stop pictures** turns them off.

**By voice:** "Look at the yard", "Is anyone in the living room?". If you don't say where ("Where is the dog?"), it searches all of them. It recognizes cameras by the registered name and **room**: fill in both.

**Change or delete a camera.** In **Vision**, use **Edit**, or the "⋯" menu to delete. Leave the password blank to keep the saved one.

**Reuse your camera settings.** You can define cameras in `studio/.env`. See [initial settings](banco.md).

## Yoosee

1. In the Yoosee app, open the camera settings and enable **RTSP** or **NVR connection**. Create a password there. The option's name varies by model.
2. Find the **IP address** in the device info or in the router. Set the router to keep this IP address.
3. In Domus, under **Vision**, register the camera with the brand **Yoosee**, its IP address, port 554, user `admin`, and the password you created.
4. Capture an image. If it appears, it can now be used for questions and routines.

| If no image appears | Try |
|---|---|
| No RTSP or NVR option in the app | Update the camera; some models, especially battery-powered ones, don't support this |
| Password rejected | It's the RTSP/NVR password, not the app account password |
| Still no image | Change the path to `/onvif1`, the larger image |
| "The camera is not answering on the network" | The computer must be on the same network as the camera; see below |
| "The camera is on but sent no picture" | It handles one connection at a time: close any other program or recorder using it |

The default is `/onvif2`, the smaller image. The username, port, and paths come from community reports, not from the manufacturer:
[Home Assistant](https://community.home-assistant.io/t/trying-to-get-ip-camera-to-work-yoosee/32842) and
[iSpy](https://www.ispyconnect.com/camera/yoosee).

**Camera behind another router.** An extra router or mesh can create its own network. Compare the first three numbers of the camera's IP with those of the computer: if they differ, one cannot see the other. Two options:

- Also connect the computer's Wi-Fi to the cameras' network, keeping the cable. Check that Wi-Fi is not disabled on Windows; or
- Put the extra router in **Access Point (AP)** mode. Everything is then on a single network, and the camera IPs change.

🟢 Tested with two real Yoosee cameras, software version 37.0.14, with Domus in WSL (December 27, 2026). First image takes 3 to 6 seconds.

⚠ With the NVR connection enabled on these cameras, **anyone on the same network sees the video without a password**. Keep visitors off this network: use the router's guest network.
Domus only sees the image: it does not move the camera or use its audio.

## Other Brands

In **Vision**, choosing the brand fills in the video path: Hikvision, Yoosee, Intelbras or Dahua, TP-Link Tapo, or Reolink. Hikvision needs no path. For **Other brand**, fill in the **RTSP path** from the manual.
For paths starting with `/onvif`, Domus tries the bridge (`yoosee.py`), then UDP and TCP; for the others, only TCP (`server.py:views`).
