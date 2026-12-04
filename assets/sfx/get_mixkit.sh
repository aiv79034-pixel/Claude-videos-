#!/bin/bash
# Mixkit (free license: OK to use in videos, not to redistribute the raw files) -> not committed.
cd "$(dirname "$0")"
get(){ [ -f "$1" ] || curl -sfL -o "$1" "$2"; }
get music_secret_garden.mp3 https://assets.mixkit.co/music/595/595.mp3
get pop.mp3     https://assets.mixkit.co/active_storage/sfx/3005/3005-preview.mp3
get impact.mp3  https://assets.mixkit.co/active_storage/sfx/772/772-preview.mp3
get ding.mp3    https://assets.mixkit.co/active_storage/sfx/933/933-preview.mp3
get pencil.mp3  https://assets.mixkit.co/active_storage/sfx/2369/2369-preview.mp3
get drone_room_tone.mp3 https://assets.mixkit.co/active_storage/sfx/3081/3081-preview.mp3
ls -la
get pop_bubble.mp3  https://assets.mixkit.co/active_storage/sfx/2357/2357-preview.mp3
get plane_flyby.mp3 https://assets.mixkit.co/active_storage/sfx/1579/1579-preview.mp3
get waves.mp3       https://assets.mixkit.co/active_storage/sfx/1204/1204-preview.mp3
get boing.mp3       https://assets.mixkit.co/active_storage/sfx/2894/2894-preview.mp3
get trombone.mp3    https://assets.mixkit.co/active_storage/sfx/744/744-preview.mp3
ls -la
