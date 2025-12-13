<?php
$API_TOKEN = "8098141845:AAFi1eWqUcUjoqSqB3ysatU-9aN2or6a13Y";
$apiURL = "https://api.telegram.org/bot$API_TOKEN/";

function sendMessage($chat_id, $text, $reply_markup=null){
    global $apiURL;
    $post_fields=['chat_id'=>$chat_id,'text'=>$text,'parse_mode'=>'HTML'];
    if($reply_markup) $post_fields['reply_markup']=json_encode($reply_markup);
    $ch=curl_init();
    curl_setopt($ch,CURLOPT_URL,$apiURL."sendMessage");
    curl_setopt($ch,CURLOPT_POST,1);
    curl_setopt($ch,CURLOPT_POSTFIELDS,$post_fields);
    curl_setopt($ch,CURLOPT_RETURNTRANSFER,true);
    curl_exec($ch); curl_close($ch);
}

function sendVideo($chat_id,$videoPath){
    global $apiURL;
    $post_fields=['chat_id'=>$chat_id,'video'=>new CURLFile(realpath($videoPath))];
    $ch=curl_init();
    curl_setopt($ch,CURLOPT_URL,$apiURL."sendVideo");
    curl_setopt($ch,CURLOPT_POST,1);
    curl_setopt($ch,CURLOPT_POSTFIELDS,$post_fields);
    curl_setopt($ch,CURLOPT_RETURNTRANSFER,true);
    curl_exec($ch); curl_close($ch);
}

$content=file_get_contents("php://input");
$update=json_decode($content,true);

if(isset($update['callback_query'])){
    $chat_id=$update['callback_query']['message']['chat']['id'];
    $data=$update['callback_query']['data']; // format|url
    list($format,$url)=explode('|',$data);
    $filename="video.mp4";

    sendMessage($chat_id,"Video yuklanmoqda ⏳, kuting...");

    // yt-dlp bilan yuklash
    $command="yt-dlp -f $format -o $filename '$url'";
    shell_exec($command);

    if(file_exists($filename)){
        sendVideo($chat_id,$filename);
        unlink($filename);
    } else sendMessage($chat_id,"Video yuklab bo‘lmadi ❌");
    exit;
}

if(isset($update['message'])){
    $chat_id=$update['message']['chat']['id'];
    $text=$update['message']['text'];

    if(strpos($text,"youtube.com")!==false||strpos($text,"youtu.be")!==false||
       strpos($text,"instagram.com")!==false||strpos($text,"facebook.com")!==false){

        $keyboard=['inline_keyboard'=>[
            [['text'=>"HD 720p",'callback_data'=>"best|$text"],['text'=>"SD 480p",'callback_data'=>"22|$text"]],
            [['text'=>"Audio MP3",'callback_data'=>"bestaudio|$text"]]
        ]];
        sendMessage($chat_id,"Video formatini tanlang ⬇️",$keyboard);

    } else sendMessage($chat_id,"Iltimos, YouTube, Instagram yoki Facebook link yuboring!");
}
?>

