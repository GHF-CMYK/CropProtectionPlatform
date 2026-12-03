declare module '@mkkellogg/gaussian-splats-3d' {
  export interface ViewerOptions {
    rootElement?: HTMLElement
    cameraUp?: number[]
    initialCameraPosition?: number[]
    initialCameraLookAt?: number[]
    selfDrivenMode?: boolean
    useBuiltInControls?: boolean
    sharedMemoryForWorkers?: boolean
    gpuAcceleratedSort?: boolean
    dynamicScene?: boolean
    antialiased?: boolean
    renderMode?: number
    logLevel?: number
    [key: string]: unknown
  }

  export interface SplatSceneOptions {
    format?: number
    splatAlphaRemovalThreshold?: number
    showLoadingUI?: boolean
    position?: number[]
    rotation?: number[]
    scale?: number[]
    progressiveLoad?: boolean
    [key: string]: unknown
  }

  export class Viewer {
    constructor(options?: ViewerOptions)
    addSplatScene(path: string, options?: SplatSceneOptions): Promise<void>
    addSplatScenes(
      scenes: Array<SplatSceneOptions & { path: string }>,
      showLoadingUI?: boolean,
    ): Promise<void>
    getSceneCount(): number
    start(): void
    stop(): void
    dispose(): Promise<void>
  }

  export const SceneFormat: {
    Ply: number
    Splat: number
    KSplat: number
    Spz: number
  }
}
