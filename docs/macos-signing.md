# Sign a TidyStage disk image

Keep signing on a trusted Mac. Never put a certificate export, password, keychain or API key in a repository, issue, build log or chat.

## Free local checks

```sh
python3 -B tools/release/build.py mac
python3 -B tools/release/test_mac.py
python3 -B tools/release/dmg.py
python3 -B tools/release/macos_release.py --check
python3 -B tools/release/macos_release.py --rehearse
```

The ordinary DMG check mounts the image and runs a synthetic recovery test. Rehearsal tests the original app, signs a disposable copy inside out with an ad hoc identity and hardened runtime, then checks both architectures, the signed container and the mounted layout. The hardened copy is never launched during rehearsal. Ad hoc libraries lack a Developer ID team. No image leaves the Mac.

## Developer ID distribution

1. Use a current [Apple Developer Program membership](https://developer.apple.com/programs/enroll/). The Account Holder creates a [Developer ID Application certificate](https://developer.apple.com/help/account/certificates/create-developer-id-certificates/). Install it with its private key in the login keychain. Check for a single valid application signing identity for your team. A DMG uses the application certificate.
2. On your own Mac, run `xcrun notarytool store-credentials TidyStage-notary`. Answer Apple's interactive prompts locally. Use a dedicated app-specific password if using Apple Account credentials. Keep it out of shell commands. Never paste it into chat.
3. Review the source and rebuild from the intended commit. Run the local checks above. Only when ready to send the **entire disk image to Apple**, replace `YOURTEAMID` with your ten-character team ID and run

```sh
python3 -B tools/release/macos_release.py --submit --team-id YOURTEAMID --profile TidyStage-notary
```

The script checks the team and secure timestamp, signs nested libraries and the helper before the app, signs the outer image and submits it to [Apple’s notary service](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution). Only an accepted submission with a valid ID proceeds to stapling. The app and the outer DMG must pass Gatekeeper assessments. The mounted app repeats the recovery test. The final image and a separate JSON receipt with the post-staple SHA-256 are saved in `dist/`. No GitHub upload occurs.

If a submission fails or times out, use `xcrun notarytool history --keychain-profile TidyStage-notary` and `xcrun notarytool log SUBMISSION_ID --keychain-profile TidyStage-notary` locally before retrying. Keep logs private. Check a quarantined download on a separate Mac before publishing. Do not bypass Gatekeeper.

## 在 Mac 上準備發行

前五道指令可免費在本機執行。演練只會使用暫時簽章，無法取得 Apple 公證。正式發行時，請由帳號持有人申請 Developer ID Application 憑證，並在自己的 Mac 上用「鑰匙圈」儲存公證所需的認證資料。只有加上 `--submit` 才會將磁碟映像檔送交 Apple。請勿把密碼、私密金鑰或憑證備份傳給別人。正式公證後，還要在另一台 Mac 實測下載、安裝與首次開啟。
