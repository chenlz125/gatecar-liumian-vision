/* GPL-3.0. C adaptation of Liumian image_editor.py render()/_falloff().
 * The Python originals are retained verbatim in lighting.py. The same exposure,
 * contrast, point and band equations are evaluated here for edited C workspaces.
 * Parameters are compile-time constants supplied through the normal V2 editor.
 */
#include "lm_lighting.h"
#include "lm_settings.h"
#include <math.h>

static float field[LM_IMAGE_H][LM_IMAGE_W];

void LM_LightingInit(void) {
    double angle = GATECAR_PARAM_LINE_ANGLE * 3.141592653589793 / 180;
    for (int y=0; y<LM_IMAGE_H; ++y) for (int x=0; x<LM_IMAGE_W; ++x) {
        double nx=2.0*x/(LM_IMAGE_W-1)-1, ny=2.0*y/(LM_IMAGE_H-1)-1;
        double value=0;
        if (GATECAR_PARAM_POINT_INTENSITY>0) {
            double d=hypot(nx-GATECAR_PARAM_POINT_X,ny-GATECAR_PARAM_POINT_Y)/GATECAR_PARAM_POINT_RADIUS;
            value+=GATECAR_PARAM_POINT_INTENSITY/(1+pow(d,GATECAR_PARAM_POINT_POWER));
        }
        if (GATECAR_PARAM_LINE_INTENSITY>0) {
            double d=fabs(-nx*sin(angle)+ny*cos(angle)-GATECAR_PARAM_LINE_OFFSET)/GATECAR_PARAM_LINE_WIDTH;
            value+=GATECAR_PARAM_LINE_INTENSITY/(1+pow(d,GATECAR_PARAM_LINE_POWER));
        }
        field[y][x]=(float)(value*255);
    }
}

void LM_LightingApply(uint8 *pixels) {
    for (int y=0; y<LM_IMAGE_H; ++y) for (int x=0; x<LM_IMAGE_W; ++x) {
        float value=(float)pixels[y*LM_IMAGE_W+x]*(float)GATECAR_PARAM_EXPOSURE;
        value=(value-128.0f)*(float)GATECAR_PARAM_CONTRAST+128.0f;
        value+=field[y][x];
        pixels[y*LM_IMAGE_W+x]=(uint8)(value<0 ? 0 : value>255 ? 255 : value);
    }
}
