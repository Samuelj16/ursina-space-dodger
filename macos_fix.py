"""macOS OpenGL 2.1 compatibility helper for Ursina 8.3.0.

On Apple Silicon / macOS, Cocoa defaults to OpenGL 2.1, which rejects Ursina's
default GLSL #version 130/140/150 shaders (causing black geometry). This helper
provides GLSL #version 120 unlit, text, and high-contrast Blinn-Phong + bump +
Fresnel rim lighting shaders, and sets the UI lens film size before the first
resize. On Windows/Linux, make_lit_shader() returns Ursina's built-in
lit_with_shadows_shader.
"""
import sys

UNLIT_120_V = '''#version 120
uniform mat4 p3d_ModelViewProjectionMatrix;
attribute vec4 p3d_Vertex;
attribute vec2 p3d_MultiTexCoord0;
attribute vec4 p3d_Color;
uniform vec2 texture_scale;
uniform vec2 texture_offset;
varying vec2 uvs;
varying vec4 vertex_color;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uvs = (p3d_MultiTexCoord0 * texture_scale) + texture_offset;
    vertex_color = p3d_Color;
}
'''

UNLIT_120_F = '''#version 120
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
varying vec2 uvs;
varying vec4 vertex_color;
void main() {
    gl_FragColor = texture2D(p3d_Texture0, uvs) * p3d_ColorScale * vertex_color;
}
'''

TEXT_120_V = '''#version 120
uniform mat4 p3d_ModelViewProjectionMatrix;
attribute vec4 p3d_Vertex;
attribute vec2 p3d_MultiTexCoord0;
attribute vec4 p3d_Color;
varying vec2 uvs;
varying vec4 vertex_color;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uvs = p3d_MultiTexCoord0;
    vertex_color = p3d_Color;
}
'''

TEXT_120_F = '''#version 120
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
varying vec2 uvs;
varying vec4 vertex_color;
void main() {
    float a = texture2D(p3d_Texture0, uvs).a;
    vec4 c = p3d_ColorScale * vertex_color;
    gl_FragColor = vec4(c.rgb, c.a * smoothstep(0.45, 0.55, a));
}
'''

# High-contrast Blinn-Phong + 3-tap texture bump + Fresnel rim (GLSL 120, macOS-safe!)
LIT_120_V = '''#version 120
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat3 p3d_NormalMatrix;
uniform vec2 texture_scale;
uniform vec2 texture_offset;
attribute vec4 p3d_Vertex;
attribute vec3 p3d_Normal;
attribute vec2 p3d_MultiTexCoord0;
attribute vec4 p3d_Color;
varying vec2 uvs;
varying vec3 view_normal;
varying vec3 view_pos;
varying vec4 vertex_color;
void main() {
    vec4 vp = p3d_ModelViewMatrix * p3d_Vertex;
    view_pos = vp.xyz;
    view_normal = normalize(p3d_NormalMatrix * p3d_Normal);
    uvs = (p3d_MultiTexCoord0 * texture_scale) + texture_offset;
    vertex_color = p3d_Color;
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
}
'''

LIT_120_F = '''#version 120
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform vec3 light_dir;
uniform vec3 light_color;
uniform vec3 ambient_color;
uniform vec3 rim_color;
uniform float shininess;
uniform float specular_strength;
uniform float bump_strength;
varying vec2 uvs;
varying vec3 view_normal;
varying vec3 view_pos;
varying vec4 vertex_color;

float luma(vec3 c) {
    return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
    vec4 tex = texture2D(p3d_Texture0, uvs) * p3d_ColorScale * vertex_color;
    vec3 N = normalize(view_normal);

    // 3-tap finite-difference bump mapping from the texture's brightness
    if (bump_strength > 0.001) {
        float eps = 0.004;
        float h0 = luma(texture2D(p3d_Texture0, uvs).rgb);
        float hx = luma(texture2D(p3d_Texture0, uvs + vec2(eps, 0.0)).rgb);
        float hy = luma(texture2D(p3d_Texture0, uvs + vec2(0.0, eps)).rgb);
        vec3 up_ref = abs(N.y) < 0.99 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
        vec3 T = normalize(cross(up_ref, N));
        vec3 B = cross(N, T);
        N = normalize(N + (T * (h0 - hx) + B * (h0 - hy)) * bump_strength * 4.5);
    }

    vec3 L = normalize(light_dir);
    vec3 V = normalize(-view_pos);
    vec3 H = normalize(L + V);

    // Harsh top-left space sunlight with slight terminator contrast
    float ndl = max(dot(N, L), 0.0);
    float diff = smoothstep(0.0, 0.92, ndl);
    float spec = pow(max(dot(N, H), 0.0), shininess) * specular_strength * step(0.02, ndl);
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0);

    vec3 lit = tex.rgb * (ambient_color + light_color * diff)
             + light_color * spec
             + rim_color * rim;
    gl_FragColor = vec4(lit, tex.a);
}
'''


def install_macos_shaders():
    if sys.platform != 'darwin':
        return
    from ursina import Entity
    from ursina.shaders.unlit_shader import unlit_shader
    from ursina.shaders.unlit_with_fog_shader import unlit_with_fog_shader
    from ursina.shaders.text_shader import text_shader

    for s in (unlit_shader, unlit_with_fog_shader):
        s.vertex = UNLIT_120_V
        s.fragment = UNLIT_120_F
        s.compile()
    text_shader.vertex = TEXT_120_V
    text_shader.fragment = TEXT_120_F
    text_shader.compile()
    Entity.default_shader = unlit_shader


def make_lit_shader(
    shininess=24.0,
    specular_strength=0.35,
    rim_color=(0.18, 0.42, 0.72),
    bump_strength=0.0,
    ambient_color=(0.07, 0.09, 0.14),
):
    """Return a high-contrast GLSL 120 lit+bump shader on macOS, or Ursina's lit_with_shadows_shader elsewhere."""
    from ursina import Shader, Vec2, Vec3
    if sys.platform != 'darwin':
        from ursina.shaders import lit_with_shadows_shader
        return lit_with_shadows_shader

    s = Shader(
        name=f'lit_120_{int(shininess)}_{int(bump_strength * 10)}',
        language=Shader.GLSL,
        vertex=LIT_120_V,
        fragment=LIT_120_F,
        default_input={
            'texture_scale': Vec2(1, 1),
            'texture_offset': Vec2(0, 0),
            # Harsh top-left sunlight in view space
            'light_dir': Vec3(-0.68, 0.62, -0.39).normalized(),
            'light_color': Vec3(1.45, 1.38, 1.28),
            'ambient_color': Vec3(*ambient_color),
            'rim_color': Vec3(*rim_color),
            'shininess': float(shininess),
            'specular_strength': float(specular_strength),
            'bump_strength': float(bump_strength),
        },
    )
    s.compile()
    return s


def fix_macos_window():
    if sys.platform != 'darwin':
        return
    from ursina import camera, scene, window
    from ursina.shaders.unlit_shader import unlit_shader

    camera.ui_lens.set_film_size(
        camera._ui_size * 0.5 * window.aspect_ratio,
        camera._ui_size * 0.5,
    )
    for root in (scene, camera.ui):
        for node in root.find_all_matches('**'):
            sh = node.getShader()
            if sh and '130' in sh.getText(sh.ST_vertex):
                node.setShader(unlit_shader._shader)
