// Technical preparation of GPT Images bitmaps. No UI artwork is drawn here.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class Phase4UiRaster
{
    static byte[] Read(Bitmap image)
    {
        var data=image.LockBits(new Rectangle(0,0,image.Width,image.Height),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
        var bytes=new byte[image.Width*image.Height*4];Marshal.Copy(data.Scan0,bytes,0,bytes.Length);image.UnlockBits(data);return bytes;
    }
    static void Write(Bitmap image,byte[] bytes)
    {
        var data=image.LockBits(new Rectangle(0,0,image.Width,image.Height),ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);
        Marshal.Copy(bytes,0,data.Scan0,bytes.Length);image.UnlockBits(data);
    }
    static Bitmap Load(string path)
    {
        using(var source=Image.FromFile(path)) { var b=new Bitmap(source.Width,source.Height,PixelFormat.Format32bppArgb);
            using(var g=Graphics.FromImage(b)){g.CompositingMode=CompositingMode.SourceCopy;g.DrawImageUnscaled(source,0,0);}return b; }
    }
    static bool Fringe(byte[] p,int i)
    {
        int b=p[i*4],g=p[i*4+1],r=p[i*4+2];
        // Background-removal contamination, not the warm cream paint itself.
        bool neutral=r>=230&&g>=230&&b>=230&&Math.Max(r,Math.Max(g,b))-Math.Min(r,Math.Min(g,b))<18;
        bool neon=(r>230&&g>230&&b<130)||(r<100&&g>235&&b>235)||(r>245&&g<50&&b<50)||(r<30&&g<30&&b>245);
        return neutral||neon;
    }
    public static string Prepare(string source,string destination,int width,int height,bool keepAspect)
    {
        using(var image=Load(source)) {
            int w=image.Width,h=image.Height,n=w*h;var p=Read(image);var visited=new bool[n];var queue=new int[n];int head=0,tail=0;
            // Flood from existing alpha, removing only attached neutral-white / neon fringe.
            for(int i=0;i<n;i++)if(p[4*i+3]<16){visited[i]=true;queue[tail++]=i;}
            int removed=0;
            while(head<tail){int i=queue[head++],x=i%w,y=i/w;
                for(int d=0;d<4;d++){int j=d==0?i-1:d==1?i+1:d==2?i-w:i+w;
                    if((d==0&&x==0)||(d==1&&x==w-1)||(d==2&&y==0)||(d==3&&y==h-1)||visited[j])continue;
                    if(Fringe(p,j)){visited[j]=true;queue[tail++]=j;removed++;}
                }
            }
            for(int i=0;i<n;i++)if(visited[i])p[4*i+3]=0;
            // Remove isolated segmentation speckles; keep every substantial disconnected glyph.
            Array.Clear(visited,0,n);int minArea=Math.Max(12,n/4000);
            for(int i=0;i<n;i++)if(!visited[i]&&p[4*i+3]>=16){head=0;tail=0;queue[tail++]=i;visited[i]=true;
                while(head<tail){int k=queue[head++],x=k%w,y=k/w;
                    for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=w||yy>=h)continue;
                        int j=yy*w+xx;if(!visited[j]&&p[4*j+3]>=16){visited[j]=true;queue[tail++]=j;}}
                }
                if(tail<minArea)for(int k=0;k<tail;k++){p[4*queue[k]+3]=0;removed++;}
            }
            int left=w,right=0,top=h,bottom=0;
            for(int y=0;y<h;y++)for(int x=0;x<w;x++)if(p[(y*w+x)*4+3]>=32){left=Math.Min(left,x);right=Math.Max(right,x);top=Math.Min(top,y);bottom=Math.Max(bottom,y);}
            if(right<=left||bottom<=top)throw new Exception("Empty generated image: "+source);
            Write(image,p);
            using(var result=new Bitmap(width,height,PixelFormat.Format32bppArgb)) {
                using(var g=Graphics.FromImage(result)){
                    g.Clear(Color.Transparent);g.CompositingMode=CompositingMode.SourceCopy;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
                    g.PixelOffsetMode=PixelOffsetMode.HighQuality;
                    int pad=width<=128?3:4;float rw=width-2*pad,rh=height-2*pad;
                    if(keepAspect){float scale=Math.Min(rw/(right-left+1),rh/(bottom-top+1));rw=(right-left+1)*scale;rh=(bottom-top+1)*scale;}
                    using(var attr=new ImageAttributes()){attr.SetWrapMode(WrapMode.TileFlipXY);
                        g.DrawImage(image,new Rectangle((int)((width-rw)/2),(int)((height-rh)/2),(int)rw,(int)rh),left,top,right-left+1,bottom-top+1,GraphicsUnit.Pixel,attr);}
                }
                // Zero alpha RGB avoids hidden white texels bleeding under filtering.
                var output=Read(result);for(int i=0;i<width*height;i++)if(output[4*i+3]==0){output[4*i]=0;output[4*i+1]=0;output[4*i+2]=0;}
                Write(result,output);result.Save(destination,ImageFormat.Png);
            }
            return "{\"rawWidth\":"+w+",\"rawHeight\":"+h+",\"fringePixelsRemoved\":"+removed+",\"crop\":["+left+","+top+","+(right-left+1)+","+(bottom-top+1)+"]}";
        }
    }
    public static string Validate(string path,bool frame)
    {
        using(var b=Load(path)){var p=Read(b);int transparent=0,solid=0,nearWhiteEdge=0;
            for(int y=0;y<b.Height;y++)for(int x=0;x<b.Width;x++){int i=y*b.Width+x,a=p[4*i+3];if(a==0)transparent++;if(a==255)solid++;
                if(a>128&&Fringe(p,i)){bool edge=false;for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
                    int xx=x+dx,yy=y+dy;if(xx>=0&&yy>=0&&xx<b.Width&&yy<b.Height&&p[(yy*b.Width+xx)*4+3]==0)edge=true;}
                    if(edge)nearWhiteEdge++;}}
            int center=b.GetPixel(b.Width/2,b.Height/2).A;
            bool ok=transparent>0&&solid>0&&b.GetPixel(0,0).A==0&&(!frame||center==0);
            return "{\"width\":"+b.Width+",\"height\":"+b.Height+",\"transparentPixels\":"+transparent+",\"opaquePixels\":"+solid+",\"centerAlpha\":"+center+",\"nearWhiteEdgePixels\":"+nearWhiteEdge+",\"passed\":"+(ok?"true":"false")+"}";
        }
    }
    public static void Proof(string[] paths,string output,bool icons)
    {
        int cell=icons?400:600,rows=(paths.Length+2)/3;using(var sheet=new Bitmap(cell*3,rows*(icons?180:270)))using(var g=Graphics.FromImage(sheet)){
            g.Clear(Color.FromArgb(223,225,217));g.InterpolationMode=InterpolationMode.HighQualityBicubic;
            using(var font=new Font("Segoe UI",10))using(var brush=new SolidBrush(Color.FromArgb(33,48,74)))
            for(int i=0;i<paths.Length;i++){int x=(i%3)*cell,y=(i/3)*(icons?180:270);
                g.DrawString(System.IO.Path.GetFileNameWithoutExtension(paths[i]),font,brush,x+12,y+8);
                using(var b=Load(paths[i])){
                    if(icons){g.DrawImage(b,x+12,y+36,100,100);g.DrawImage(b,x+160,y+50,24,24);
                        // A second real 24px raster on a contrasting dark surface.
                        g.FillRectangle(Brushes.DimGray,x+210,y+40,54,54);g.DrawImage(b,x+225,y+55,24,24);
                        g.DrawString("128 source / 24 px light / 24 px dark",font,brush,x+12,y+148);
                    }else{float sc=Math.Min((cell-32f)/b.Width,210f/b.Height);int w=(int)(b.Width*sc),h=(int)(b.Height*sc);
                        g.FillRectangle(Brushes.DimGray,x+12,y+38,cell-24,215);g.DrawImage(b,x+16,y+42,w,h);}
                }
            }
            sheet.Save(output,ImageFormat.Png);
        }
    }
    public static void NineSliceProof(string[] paths,int[][] borders,string output)
    {
        using(var sheet=new Bitmap(1000,paths.Length*220))using(var g=Graphics.FromImage(sheet))
        using(var font=new Font("Segoe UI",11))using(var brush=new SolidBrush(Color.FromArgb(245,233,200))){
            g.Clear(Color.FromArgb(75,85,90));g.InterpolationMode=InterpolationMode.HighQualityBicubic;
            for(int k=0;k<paths.Length;k++)using(var b=Load(paths[k])){
                g.DrawString(System.IO.Path.GetFileNameWithoutExtension(paths[k])+" / 9-slice stretched",font,brush,14,k*220+8);
                int[] v=borders[k];int l=v[0],r=v[1],t=v[2],bt=v[3];
                // Review at half size to fit a single proof sheet; source cut lines stay exact.
                string name=System.IO.Path.GetFileNameWithoutExtension(paths[k]);
                int dw=1800,dh=name.StartsWith("ui_button")?160:name.StartsWith("ui_gauge")?96:name=="ui_keycap"?128:name=="ui_card"?256:Math.Max(t+bt+32,480);
                float[] sx={0,l,b.Width-r,b.Width},sy={0,t,b.Height-bt,b.Height};
                float[] dx={0,l,dw-r,dw},dy={0,t,dh-bt,dh};float scale=Math.Min(960f/dw,175f/dh);
                for(int y=0;y<3;y++)for(int x=0;x<3;x++){
                    var dest=new RectangleF(16+dx[x]*scale,k*220+38+dy[y]*scale,(dx[x+1]-dx[x])*scale,(dy[y+1]-dy[y])*scale);
                    g.DrawImage(b,dest,new RectangleF(sx[x],sy[y],sx[x+1]-sx[x],sy[y+1]-sy[y]),GraphicsUnit.Pixel);
                }
            }
            sheet.Save(output,ImageFormat.Png);
        }
    }
}
