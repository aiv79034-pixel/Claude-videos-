#!/bin/bash
# Mixkit (Mixkit License: free to use in videos; raw files not redistributed -> not committed)
cd "$(dirname "$0")"
get(){ [ -f "$1" ] || curl -sfL -o "$1" "$2"; }
get bgm_comical.mp3        https://assets.mixkit.co/music/2/2.mp3
get bgm_kidding_around.mp3 https://assets.mixkit.co/music/9/9.mp3
get pop_bubble.mp3   https://assets.mixkit.co/active_storage/sfx/2357/2357-preview.mp3
get pop_hard.mp3     https://assets.mixkit.co/active_storage/sfx/2364/2364-preview.mp3
get pop_long.mp3     https://assets.mixkit.co/active_storage/sfx/2358/2358-preview.mp3
get whoosh_fast.mp3  https://assets.mixkit.co/active_storage/sfx/1490/1490-preview.mp3
get whoosh_cine.mp3  https://assets.mixkit.co/active_storage/sfx/1492/1492-preview.mp3
get whoosh_swirl.mp3 https://assets.mixkit.co/active_storage/sfx/1493/1493-preview.mp3
get whoosh_air.mp3   https://assets.mixkit.co/active_storage/sfx/1489/1489-preview.mp3
get sparkle.mp3      https://assets.mixkit.co/active_storage/sfx/2350/2350-preview.mp3
get boing.mp3        https://assets.mixkit.co/active_storage/sfx/2894/2894-preview.mp3
get fail_low.mp3     https://assets.mixkit.co/active_storage/sfx/2876/2876-preview.mp3
get punch.mp3        https://assets.mixkit.co/active_storage/sfx/2151/2151-preview.mp3
get slide.mp3        https://assets.mixkit.co/active_storage/sfx/2888/2888-preview.mp3
