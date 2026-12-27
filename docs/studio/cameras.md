# IP Cameras, including Yoosee

Domus reads cameras via **RTSP**, directly over the home network. Images do not pass through the manufacturer's website.

## Live View

In **Home**, each camera has its own tab. Click it to see a live feed, approximately 8 frames per second, with Domus interpreting what is displayed. **Capture frame** freezes the image; **Close image** releases the camera. 🟢 Tested with a Hikvision DS-2CD3125G0-IS: 1.2 seconds to first image.

**All together:** In **Home**, under the **Home Cameras** section, click **View All Live**. Click an image to zoom in. **Stop live view** disables the feed.

**Via voice:** "Look at the yard", "Is someone in the living room?". Without specifying a location ("Where is the dog?"), it searches across all cameras. The name and **room** you've registered are what it recognizes: please fill in both.

**Reuse your camera settings.** You can define cameras in `studio/.env`. See [initial settings](banco.md).

## Yoosee

1. In the Yoosee app, open the camera settings and enable **RTSP** or **NVR connection**. Create a password there. The name changes based on the model.
2. Find the **IP address** in the device info or router settings. Request the router to keep this IP address.
3. In Domus, under **Vision**, register the camera with type **Yoosee**, IP address, port 554, user `admin`, and the password you created.
4. Capture an image. If it appears, it can now be used for questions and routines.

| If no image appears | Try |
|---|---|
| No RTSP or NVR option in the app | Update the camera; some models, especially battery-powered ones, don't support this |
| Password rejected | It's the RTSP/NVR password, not the app account password |
| Still no image | Change the path to `/onvif1`, for a larger image |
| "Camera not responding on the network" | The computer must be on the same network as the camera; see below |
| "Camera is on, but not sending image" | It handles one connection at a time: close another program or recorder using it |

The default is `/onvif2`, a smaller image. The username, port, and paths are based on community reports, not official manufacturer documentation:
[Home Assistant](https://community.home-assistant.io/t/trying-to-get-ip-camera-to-work-yoosee/32842) and
[iSpy](https://www.ispyconnect.com/camera/yoosee).

**Camera behind another router.** An extra router or mesh network can create a separate network. Compare the first three numbers of the camera's IP with those of the computer: if they differ, one cannot see the other. Two options:

- Connect the computer's Wi-Fi to the camera's network while keeping the Ethernet cable. Check that Wi-Fi is not disabled on Windows; or
- Put the extra router in **Access Point (AP)** mode. Everything operates on one network, and the camera IPs change.

🟢 Tested with two real Yoosee cameras, software version 37.0.14, with Domus in WSL (December 27, 2026). First image takes 3 to 6 seconds.

⚠ With NVR connection enabled on these cameras, **anyone on the same network sees the video without a password**. Do not allow visitors on this network: use the guest network on your router.
Domus only sees the image — it does not control the camera or use its audio.

## Other Brands

Hikvision uses the type **Hikvision or RTSP** without a path. For other brands, fill in the **RTSP Path** from the manual.
For paths starting with `/onvif`, Domus tries the bridge (`yoosee.py`), then UDP and TCP; for others, it only uses TCP (`server.py:views`).
