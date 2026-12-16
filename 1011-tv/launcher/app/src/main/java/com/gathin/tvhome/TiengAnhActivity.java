package com.gathin.tvhome;

import android.graphics.Color;

/**
 * The "Tiếng Anh" tile: English dictation (tieng-anh/ in the 1011 repo). Videos play from YouTube inside the page;
 * the page reads the remote itself (OK, arrows) and handles Back through TVNav.back (player -> its video list).
 */
public class TiengAnhActivity extends WebTileActivity {

    @Override
    String url() {
        return "https://playmakerino.github.io/1011/tieng-anh/";
    }

    @Override
    int background() {
        return Color.BLACK;
    }
}
